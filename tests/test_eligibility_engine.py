import copy
import json
import unittest

from pydantic import ValidationError

from agents.eligibility_engine import (
    validate_student,
    ROOT, Rule, ScholarshipPolicy, StudentProfile, evaluate_eligibility,
    evaluate_rule, normalize_degree, run,
)
from scholarship_extractor import Scholarship


class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.record = Scholarship.model_validate(json.loads((ROOT / "examples/scholarships.json").read_text(encoding="utf-8"))[0])
        self.policy = ScholarshipPolicy.model_validate(json.loads((ROOT / "data/rules/scholarship_rules.json").read_text(encoding="utf-8"))[0])
        self.document = (ROOT / "dataset/scholarship_1_nus.txt").read_text(encoding="utf-8")
        # target_degree is the level applied for; current_degree is what the student holds now and is never used instead.
        self.student = StudentProfile(id="test", name="Test", target_degree="bachelor", current_degree="THPT", gpa=3.2, ielts=6.5)

    def evaluate(self, student=None, policy=None, record=None):
        return evaluate_eligibility(student or self.student, record or self.record, self.document, policy or self.policy)

    def test_actual_dataset_has_308_comparisons(self):
        result = run(ROOT / "dataset/student_profile/students_mock_data.json", ROOT / "examples/scholarships.json", ROOT / "data/rules/scholarship_rules.json", ROOT / "dataset")
        self.assertEqual(result["summary"], {"students": 28, "scholarships": 11, "comparisons": 308, "eligible": 3, "ineligible": 203, "needs_review": 102})
        self.assertEqual(len({(r["student_id"], r["scholarship_name"]) for r in result["results"]}), 308)

    def test_degree_alias_and_unknown(self):
        self.assertEqual(normalize_degree(" ĐẠI HỌC "), normalize_degree("Cử nhân"))
        self.assertEqual(StudentProfile(id="x", name="X", target_degree=" Thạc sĩ ").target_degree, "master")
        # Without a target level the degree rule stays unknown, even when the current level is known.
        self.student.target_degree = None
        check = self.evaluate()["checks"][0]
        self.assertEqual((check["status"], check["reason_types"]), ("unknown", ["degree_semantics_unverified"]))

    def test_wrong_degree_fails_despite_other_unknowns(self):
        self.student.target_degree = "phd"
        self.assertEqual(self.evaluate()["status"], "ineligible")

    def test_low_scores_not_rejected_without_published_threshold(self):
        self.student.gpa = 2.0
        self.student.ielts = None
        result = self.evaluate()
        self.assertEqual(result["status"], "needs_review")
        self.assertTrue(all(check["status"] == "unknown" for check in result["checks"] if check["rule_id"] in {"gpa", "ielts"}))

    def test_incomplete_policy_cannot_produce_eligible(self):
        policy = self.policy.model_copy(deep=True)
        policy.rules = [policy.rules[0]]
        policy.groups = [policy.groups[0].model_copy(update={"members": [policy.rules[0].id]})]
        policy.root_group = policy.groups[0].id
        self.assertEqual(self.evaluate(policy=policy)["status"], "needs_review")
        # Synthetic complete policy tests the decision branch, not real NUS coverage.
        policy.coverage_complete = True
        self.assertEqual(self.evaluate(policy=policy)["status"], "eligible")

    def test_fabricated_extraction_cannot_produce_ineligible(self):
        # The degree rule depends on study_level, so a made-up quote there leaves the failure undecided.
        record = self.record.model_copy(deep=True)
        record.study_level.evidence_quote = "Fabricated quote"
        self.student.target_degree = "phd"
        self.assertEqual(self.evaluate(record=record)["status"], "needs_review")

    def test_fabricated_quote_elsewhere_blocks_only_eligible(self):
        # A made-up quote in a field no failing rule uses does not cancel a failure on verified evidence,
        # but it does stop an eligible decision (docs/eligibility_rules_v3.md).
        record = self.record.model_copy(deep=True)
        record.country.evidence_quote = "Fabricated quote"
        self.student.target_degree = "phd"
        self.assertEqual(self.evaluate(record=record)["status"], "ineligible")
        policy = self.policy.model_copy(deep=True)
        policy.rules = [policy.rules[0]]
        policy.groups = [policy.groups[0].model_copy(update={"members": [policy.rules[0].id]})]
        policy.root_group = policy.groups[0].id
        policy.coverage_complete = True
        self.student.target_degree = "bachelor"
        self.assertEqual(self.evaluate(record=record, policy=policy)["status"], "needs_review")
        self.assertEqual(self.evaluate(policy=policy)["status"], "eligible")

    def test_unverified_rule_cannot_fail_student(self):
        policy = self.policy.model_copy(deep=True)
        policy.rules[0].evidence_quote = "Fabricated rule evidence"
        self.student.target_degree = "phd"
        self.assertEqual(self.evaluate(policy=policy)["status"], "needs_review")

    def test_numeric_threshold_and_scale(self):
        record = self.record.model_copy(deep=True)
        # Written like the dataset; a threshold is used only when Python can read it from the source line.
        quote = "GPA đầu vào tối thiểu: 3.2/4.0"
        # The extracted value must keep the source wording, or the threshold is not trusted.
        record.eligibility.gpa_requirement.value = quote
        record.eligibility.gpa_requirement.evidence_quote = quote
        rule = Rule(id="test_gpa", label="GPA", condition_type="mandatory", student_field="gpa", operator="minimum", expected=3.2, gpa_scale=4.0, scholarship_field="eligibility.gpa_requirement", evidence_quote=quote, evidence_span=quote, note="Synthetic threshold for tests")
        def check():
            return evaluate_rule(self.student, record, quote, rule)["status"]
        self.assertEqual(check(), "unknown")
        self.student.gpa_scale = 4.0
        self.assertEqual(check(), "pass")
        self.student.gpa = 3.19
        self.assertEqual(check(), "fail")
        self.student.gpa_scale = 10.0
        self.assertEqual(check(), "unknown")
        self.student.gpa = None
        self.assertEqual(check(), "unknown")

    def test_invalid_student_data_rejected(self):
        # A wrong type is refused by the schema.
        for patch in ({"gpa": True}, {"ielts": "7"}, {"target_degree": "diploma"}):
            with self.assertRaises(ValidationError):
                StudentProfile.model_validate(self.student.model_dump() | patch)
        # A number out of range is kept but reported, so the rules that use it stay unknown.
        for patch, field in (({"ielts": 10}, "ielts"), ({"gpa": -1}, "gpa"), ({"gpa": 5, "gpa_scale": 4}, "gpa")):
            _, report = validate_student(self.student.model_dump() | patch)
            self.assertEqual(next(item["status"] for item in report["fields"] if item["field"] == field), "invalid_number")

    def test_evaluation_does_not_mutate_inputs(self):
        before = copy.deepcopy(self.student.model_dump())
        self.evaluate()
        self.assertEqual(before, self.student.model_dump())


if __name__ == "__main__":
    unittest.main()
