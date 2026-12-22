"""Hand-written expectations for the 28 synthetic profiles and scholarships 6-10. No LLM calls."""

from datetime import date
import json
from pathlib import Path
import unittest

from agents.eligibility_engine import evaluate_eligibility
from scholarship_extractor import Scholarship
from scholarship_extractor.assessment import closing_date
from scholarship_extractor.recommendations import EligibilityResult
from scholarship_extractor.rules import Rule, ScholarshipPolicy, StudentProfile
from scholarship_extractor.validation import validate_rule_evidence, validate_student

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


CASES = read("data/evaluation/dataset_cases.json")


class DatasetCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.students = {row["id"]: row for row in read("dataset/student_profile/students_mock_data.json")}
        cls.policies = {row["source_file"]: ScholarshipPolicy.model_validate(row) for row in read("data/rules/scholarship_rules.json")}
        cls.records = {row["name"]["value"]: Scholarship.model_validate(row) for row in read("examples/scholarships.json")}

    def evaluate(self, payload, source_file, as_of=None):
        policy = self.policies[source_file]
        document = (ROOT / "dataset" / source_file).read_text(encoding="utf-8-sig")
        return evaluate_eligibility(StudentProfile.model_validate(payload), self.records[policy.scholarship_name], document, policy, as_of)

    def assert_parts(self, result, rules, groups):
        actual_rules = {check["rule_id"]: check["status"] for check in result["checks"]}
        actual_groups = {group["id"]: group["status"] for group in result["group_results"]}
        self.assertEqual({key: actual_rules.get(key) for key in rules}, rules)
        self.assertEqual({key: actual_groups.get(key) for key in groups}, groups)

    def test_every_student_is_synthetic_and_has_a_case(self):
        self.assertEqual([case["student_id"] for case in CASES["student_cases"]], list(self.students))
        self.assertTrue(all(row["data_origin"] == "synthetic" for row in self.students.values()))

    def test_application_keys_exist_in_policies(self):
        known = {rule.student_field for policy in self.policies.values() for rule in policy.rules if rule.unit == "date"}
        for row in self.students.values():
            for scholarship, events in row["applications"].items():
                for event in events:
                    self.assertIn(f"applications.{scholarship}.{event}.submitted_at", known, row["id"])

    def test_student_cases(self):
        for case in CASES["student_cases"]:
            payload = self.students[case["student_id"]]
            for expected in case["expected_assessments"]:
                with self.subTest(student=payload["id"], source=expected["source_file"]):
                    result = self.evaluate(payload, expected["source_file"])
                    self.assertEqual(result["status"], expected["status"])
                    self.assert_parts(result, expected["rules"], expected["groups"])
            fields = {item["field"]: item["status"] for item in validate_student(payload)[1]["fields"]}
            for expected in case["expected_validation"]:
                with self.subTest(student=payload["id"], field=expected["field"]):
                    self.assertEqual(fields.get(expected["field"]), expected["status"])

    def test_only_invalid_or_contradictory_profiles_have_validation_errors(self):
        for case in CASES["student_cases"]:
            _, report = validate_student(self.students[case["student_id"]])
            has_error = any(item["severity"] == "error" for item in report["fields"])
            with self.subTest(student=case["student_id"]):
                self.assertEqual(has_error, case["data_quality"] in {"invalid", "contradictory"})

    def test_review_stage_cases(self):
        for case in CASES["review_stage_cases"]:
            with self.subTest(student=case["student_id"], source=case["source_file"]):
                result = self.evaluate(self.students[case["student_id"]], case["source_file"])
                self.assertEqual(result["status"], "needs_review")
                self.assertEqual(result["review_summary"]["stage"], case["stage"])
                self.assertEqual(result["review_summary"]["submission_state"], case["submission_state"])
                EligibilityResult.model_validate(result)

    def test_only_the_synthetic_demo_policy_is_marked_complete(self):
        self.assertEqual([source for source, policy in self.policies.items() if policy.coverage_complete], ["scholarship_x11_demo.txt"])

    def test_demo_scholarship_produces_all_three_statuses(self):
        actual = {}
        for student_id, payload in self.students.items():
            result = self.evaluate(payload, "scholarship_x11_demo.txt", date(2026, 12, 20))
            EligibilityResult.model_validate(result)
            actual.setdefault(result["status"], []).append(student_id)
        expected = CASES["demo_assessments"]
        others = [key for key in self.students if key not in expected["eligible"] + expected["needs_review"]]
        self.assertEqual(actual, {**expected, "ineligible": others})

    def test_demo_submission_cases(self):
        for case in CASES["demo_cases"]:
            payload = json.loads(json.dumps(self.students[case["student"]]))
            payload["applications"]["scholarship_x11_demo"] = {"scholarship_application": {
                "status": "submitted", "submitted_at": case["submitted_at"], "planned_submission_at": None}}
            with self.subTest(reason=case["reason"]):
                result = self.evaluate(payload, "scholarship_x11_demo.txt", date(2026, 12, 20))
                self.assertEqual(result["status"], case["status"])

    def test_deadline_alerts_match_expected_pairs(self):
        as_of = date.fromisoformat(CASES["deadline_alert_as_of"])
        actual = {}
        for source in self.policies:
            for student_id, payload in self.students.items():
                result = self.evaluate(payload, source, as_of)
                if (result["review_summary"] or {}).get("deadline_alerts"):
                    actual.setdefault(source, []).append(student_id)
                    self.assertEqual(result["status"], "needs_review")
                    EligibilityResult.model_validate(result)
        self.assertEqual(actual, CASES["deadline_alert_pairs"])

    def test_past_deadline_changes_the_advice_not_the_status(self):
        source = "scholarship_9_fulbright_vn.txt"
        field = "applications.scholarship_9_fulbright_vn.scholarship_application.submitted_at"
        for as_of, action_type in ((date(2026, 4, 15), "plan_submission"), (date(2026, 4, 16), "confirm_past_deadline")):
            with self.subTest(as_of=as_of):
                result = self.evaluate(self.students["S19"], source, as_of)
                self.assertEqual(result["status"], "needs_review")
                task = next(item for item in result["verification_checklist"] if item["field"] == field)
                self.assertEqual(task["action_type"], action_type)

    def test_closing_date_never_invents_a_year(self):
        cases = {"2027-01-15": date(2027, 1, 15), "15/10/2026 đến 01/04/2027 (16:00 CET)": date(2027, 4, 1),
                 "08/02 đến 24/02/2027 (14:59 CET)": date(2027, 2, 24), "26/01/2027 12:00 giờ Anh": date(2027, 1, 26),
                 "10/01 đến 20/02 hằng năm": None, "31/02/2027": None, None: None}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(closing_date(text), expected)

    def test_checklist_has_no_unneeded_student_data_tasks(self):
        as_of = date(2026, 12, 20)
        for source in self.policies:
            for payload in self.students.values():
                with self.subTest(student=payload["id"], source=source):
                    result = self.evaluate(payload, source, as_of)
                    for task in result["verification_checklist"]:
                        if task["action_type"] in {"provide_data", "plan_submission", "confirm_past_deadline", "assess_student_condition"}:
                            self.assertTrue(task["blocks_current_decision"])
        # S03 already satisfies the English OR group through IELTS.
        result = self.evaluate(self.students["S03"], "scholarship_9_fulbright_vn.txt", as_of)
        self.assertFalse({"facts.toefl_ibt", "facts.toefl_essentials", "facts.duolingo"}
                         & {task["field"] for task in result["verification_checklist"]})
        # Wrong data stays actionable even when the pair has already failed.
        result = self.evaluate(self.students["S07"], "scholarship_5_oxford.txt", as_of)
        self.assertEqual(result["status"], "ineligible")
        self.assertTrue(any(task["action_type"] == "correct_or_verify_data" for task in result["verification_checklist"]))

    def test_review_summary_is_only_for_needs_review(self):
        result = self.evaluate(self.students["S04"], "scholarship_2_kth.txt")
        self.assertEqual(result["status"], "ineligible")
        self.assertIsNone(result["review_summary"])

    def test_citizenship_flag_conflicts(self):
        eu, efta = "facts.outside_eu_eea", "facts.outside_eu_eea_efta"
        cases = [("Đức", True, {eu, efta}), (" GERMANY ", True, {eu, efta}), ("Na Uy", True, {eu, efta}),
                 ("Thụy Sĩ", True, {efta}), ("Đức", False, set()), ("Việt Nam", True, set()), ("Quốc gia chưa rõ", True, set())]
        for citizenship, outside, expected in cases:
            with self.subTest(citizenship=citizenship, outside=outside):
                facts = {"citizenship": citizenship, "outside_eu_eea": outside, "outside_eu_eea_efta": outside}
                _, report = validate_student({"id": "s", "name": "s", "facts": facts})
                self.assertEqual({item["field"] for item in report["fields"] if item["status"] == "value_mismatch"}, expected)

    def test_threshold_cases(self):
        for case in CASES["threshold_cases"]:
            policy = self.policies[case["source_file"]]
            degree = next(rule.expected for rule in policy.rules if rule.id == "target_degree")
            payload = {"id": case["id"], "name": "Giả lập", "data_origin": "synthetic", "target_degree": degree, **case["student"]}
            with self.subTest(case=case["id"], reason=case["reason"]):
                self.assert_parts(self.evaluate(payload, case["source_file"]), case["expected_rules"], case["expected_groups"])

    def test_invalid_payload_cases(self):
        for case in CASES["invalid_payload_cases"]:
            _, report = validate_student(case["payload"])
            with self.subTest(case=case["id"]):
                self.assertEqual(report["schema_status"], case["expected_schema_status"])
                self.assertIn((case["expected_field"]["field"], case["expected_field"]["status"]),
                              {(item["field"], item["status"]) for item in report["fields"]})

    def test_automatic_rules_match_their_source_line(self):
        for policy in self.policies.values():
            document = (ROOT / "dataset" / policy.source_file).read_text(encoding="utf-8-sig")
            for rule in policy.rules:
                if rule.operator != "manual":
                    with self.subTest(source=policy.source_file, rule=rule.id):
                        self.assertEqual(validate_rule_evidence(rule, self.records[policy.scholarship_name], document)[0], "verified")

    def test_altered_threshold_or_gpa_scale_is_not_verified(self):
        source = "scholarship_6_turkiye.txt"
        policy = self.policies[source]
        document = (ROOT / "dataset" / source).read_text(encoding="utf-8-sig")
        raw = next(rule for rule in policy.rules if rule.id == "health_gpa").model_dump()
        for change in ({"expected": 70}, {"expected": 3.6, "gpa_scale": 4}, {"gpa_scale": 200}):
            with self.subTest(change=change):
                status, _ = validate_rule_evidence(Rule.model_validate(raw | change), self.records[policy.scholarship_name], document)
                self.assertEqual(status, "value_mismatch")


if __name__ == "__main__":
    unittest.main()
