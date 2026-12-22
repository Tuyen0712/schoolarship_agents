"""Offline acceptance cases for B1.1/B1.2; no LLM or network calls."""

import copy
import itertools
import json
from pathlib import Path
import unittest

from pydantic import ValidationError

from agents.eligibility_engine import evaluate_eligibility, evaluate_rule
from scholarship_extractor import Scholarship
from scholarship_extractor.schemas import Deadline
from scholarship_extractor.rules import Rule, ScholarshipPolicy, StudentProfile, combine, evaluate_groups
from scholarship_extractor.validation import date_check, validate_scholarship, validate_student, validate_text

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


CASES = read("data/evaluation/baseline_cases.json")


class AcceptanceCases(unittest.TestCase):
    def run_case(self, kind, case):
        if kind == "group_cases":
            self.assertEqual(combine(case["operator"], case["child_statuses"]), case["expected"])
            return
        if kind == "decision_cases":
            fixture = read(case["fixture"])
            fixture["policy"].update(case.get("policy_overrides", {}))
            result = evaluate_eligibility(StudentProfile.model_validate(case["student"]),
                                          Scholarship.model_validate(fixture["scholarship"]), fixture["document"],
                                          ScholarshipPolicy.model_validate(fixture["policy"]))
            self.assertEqual(result["status"], case["expected"])
            return
        if kind == "rule_cases":
            policy = next(p for p in read(CASES["production_references"]["policies"]) if p["scholarship_name"] == case["scholarship"])
            policy = ScholarshipPolicy.model_validate(policy)
            record = next(r for r in read(CASES["production_references"]["extractions"]) if r["name"]["value"] == case["scholarship"])
            document = (ROOT / "dataset" / policy.source_file).read_text(encoding="utf-8-sig")
            rule = next(r for r in policy.rules if r.id == case["rule_id"])
            result = evaluate_rule(StudentProfile.model_validate(case["student"]), Scholarship.model_validate(record), document, rule)
            expected = case["expected"]
            self.assertEqual(result["status"], expected["status"])
            for key in ("reason_types_contains",):
                if key in expected:
                    self.assertIn(expected[key], result["reason_types"])
            for reason in expected.get("reason_types_contains_all", []):
                self.assertIn(reason, result["reason_types"])
            if "reason_types_excludes" in expected:
                self.assertNotIn(expected["reason_types_excludes"], result["reason_types"])
            return
        operation = case["operation"]
        if operation == "validate_student":
            _, report = validate_student(case["payload"])
            item = next(f for f in report["fields"] if f["field"] == case["expected_field"]["field"])
            self.assertEqual(item["status"], case["expected_field"]["status"])
        elif operation == "date_check":
            self.assertEqual(date_check(case["text"]), case["expected"])
        elif operation == "validate_text":
            result = validate_text(case["field"], case["value"], case["quote"], case["document"])
            self.assertEqual(result["status"], case["expected"])
        elif operation == "validate_scholarship":
            record = read("examples/scholarships.json")[case["extraction_index"]]
            document = (ROOT / "dataset" / case["source_file"]).read_text(encoding="utf-8-sig")
            report = validate_scholarship(record, document)
            for expected in case["expected_fields"]:
                actual = next(item for item in report["fields"] if item["field"] == expected["field"])
                for key, value in expected.items():
                    self.assertEqual(actual[key], value)
        else:
            self.fail("Unrecognized acceptance operation")


def install_case(kind, case):
    def test(self):
        self.run_case(kind, case)
    setattr(AcceptanceCases, "test_" + case["id"], test)


for kind in ("rule_cases", "group_cases", "validation_cases", "decision_cases"):
    for case in CASES[kind]:
        install_case(kind, case)


class ConsistencyTests(unittest.TestCase):
    def test_degree_aliases_and_no_fallback(self):
        for value in ("Thạc sĩ", " MASTER ", "master"):
            self.assertEqual(StudentProfile(id="s", name="s", target_degree=value).target_degree, "master")
        self.assertIsNone(StudentProfile(id="s", name="s", current_degree="Thạc sĩ", degree="master", degree_is_target=True).target_degree)
        with self.assertRaises(ValidationError):
            StudentProfile(id="s", name="s", target_degree="unknown-degree")

    def test_null_stage_gets_workflow_flag_without_guessing(self):
        deadline = Deadline(stage=None, date_text="15/01/2027", time_text=None, timezone=None,
                            note=None, evidence_quote="Hạn: 15/01/2027")
        self.assertIsNone(deadline.stage)
        self.assertTrue(deadline.verification_required)
        self.assertIsNotNone(deadline.verification_note)
        self.assertEqual(deadline.date_text, "15/01/2027")

    def test_stage_and_flag_reject_wrong_types(self):
        payload = dict(stage="scholarship_application", date_text="15/01/2027", time_text=None,
                       timezone=None, note=None, evidence_quote="Hạn: 15/01/2027")
        for override in ({"stage": "Hạn chung"}, {"verification_required": None}, {"verification_required": "true"}):
            with self.subTest(override=override), self.assertRaises(ValidationError):
                Deadline(**(payload | override))

    def test_flag_true_needs_note(self):
        with self.assertRaises(ValidationError):
            Deadline(stage="scholarship_application", date_text="15/01/2027", time_text=None,
                     timezone=None, note=None, verification_required=True, evidence_quote="Hạn: 15/01/2027")

    def test_manual_rules_have_explicit_categories(self):
        for raw in read("data/rules/scholarship_rules.json"):
            policy = ScholarshipPolicy.model_validate(raw)
            for rule in policy.rules:
                if rule.operator == "manual":
                    self.assertIsNotNone(rule.review_reason)
        data = read("data/rules/scholarship_rules.json")[0]["rules"][1]
        data.pop("review_reason")
        with self.assertRaises(ValidationError):
            Rule.model_validate(data)

    def test_all_truth_table_pairs(self):
        expected_and = {("pass", "pass"): "pass", ("pass", "fail"): "fail", ("pass", "unknown"): "unknown",
                        ("fail", "pass"): "fail", ("fail", "fail"): "fail", ("fail", "unknown"): "fail",
                        ("unknown", "pass"): "unknown", ("unknown", "fail"): "fail", ("unknown", "unknown"): "unknown"}
        expected_or = {("pass", "pass"): "pass", ("pass", "fail"): "pass", ("pass", "unknown"): "pass",
                       ("fail", "pass"): "pass", ("fail", "fail"): "fail", ("fail", "unknown"): "unknown",
                       ("unknown", "pass"): "pass", ("unknown", "fail"): "unknown", ("unknown", "unknown"): "unknown"}
        for states in itertools.product(("pass", "fail", "unknown"), repeat=2):
            self.assertEqual(combine("AND", list(states)), expected_and[states])
            self.assertEqual(combine("OR", list(states)), expected_or[states])

    def test_nested_groups_and_nonmandatory_fail(self):
        data = read("data/evaluation/fixtures/demo.json")["policy"]
        base = data["rules"][0]
        data["rules"] = [dict(base, id=key) for key in ("a", "b", "c")]
        data["rules"].append(dict(base, id="preference", condition_type="preference"))
        data["groups"] = [{"id": "options", "operator": "OR", "members": ["a", "b"]},
                          {"id": "eligibility", "operator": "AND", "members": ["options", "c"]}]
        policy = ScholarshipPolicy.model_validate(data)
        checks = [{"rule_id": key, "status": state} for key, state in (("a", "fail"), ("b", "pass"), ("c", "pass"), ("preference", "fail"))]
        self.assertEqual(evaluate_groups(policy, checks)[0], "pass")
        checks[1]["status"] = "unknown"
        self.assertEqual(evaluate_groups(policy, checks)[0], "unknown")
        with self.assertRaises(ValueError):
            evaluate_groups(policy, checks[:-1])

    def test_invalid_group_graphs(self):
        data = read("data/evaluation/fixtures/demo.json")["policy"]
        for members in (["absent"], ["eligibility"], ["target_degree", "target_degree"]):
            bad = copy.deepcopy(data)
            bad["groups"][0]["members"] = members
            with self.subTest(members=members), self.assertRaises(ValidationError):
                ScholarshipPolicy.model_validate(bad)

    def test_boolean_is_not_numeric_score(self):
        student, report = validate_student({"id": "s", "name": "s", "ielts": True})
        self.assertIsNone(student)
        self.assertEqual(report["schema_status"], "schema_invalid")

    def test_policy_expected_cannot_override_source_meaning(self):
        data = read("data/evaluation/fixtures/demo.json")
        rule_data = data["policy"]["rules"][0] | {"expected": "bachelor"}
        result = evaluate_rule(StudentProfile(id="s", name="s", target_degree="master"),
                               Scholarship.model_validate(data["scholarship"]), data["document"], Rule.model_validate(rule_data))
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["validation_status"], "value_mismatch")

    def test_exported_schema_matches_model(self):
        self.assertEqual(read("schemas/scholarship.schema.json"), Scholarship.model_json_schema())

    def test_sample_and_profile_contracts(self):
        for payload in read("examples/scholarships.json"):
            record = Scholarship.model_validate(payload)
            for deadline in record.deadlines.value or []:
                self.assertIsInstance(deadline.verification_required, bool)
                if deadline.stage is None:
                    self.assertTrue(deadline.verification_required)
        for payload in read("dataset/student_profile/students_mock_data.json"):
            student = StudentProfile.model_validate(payload)
            self.assertIn(student.target_degree, {"bachelor", "master", "phd"})
            self.assertIsNotNone(student.current_degree)


if __name__ == "__main__":
    unittest.main()
