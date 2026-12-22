import copy
import json
import unittest

from pydantic import ValidationError

from agents.eligibility_engine import (
    ROOT, Rule, ScholarshipPolicy, StudentProfile, evaluate_eligibility,
    evaluate_rule, normalize_degree, run,
)
from scholarship_extractor import Scholarship


class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.record = Scholarship.model_validate(json.loads((ROOT / "examples/scholarships.json").read_text(encoding="utf-8"))[0])
        self.policy = ScholarshipPolicy.model_validate(json.loads((ROOT / "data/rules/scholarship_rules.json").read_text(encoding="utf-8"))[0])
        self.document = (ROOT / "dataset/scholarship_1_nus.txt").read_text(encoding="utf-8")
        self.student = StudentProfile(id="test", name="Test", degree="Đại học", gpa=3.2, ielts=6.5)

    def evaluate(self, student=None, policy=None, record=None):
        return evaluate_eligibility(student or self.student, record or self.record, self.document, policy or self.policy)

    def test_actual_dataset_has_308_comparisons(self):
        result = run(ROOT / "dataset/student_profile/students_mock_data.json", ROOT / "examples/scholarships.json", ROOT / "data/rules/scholarship_rules.json", ROOT / "dataset")
        self.assertEqual(result["summary"], {"students": 28, "scholarships": 11, "comparisons": 308, "eligible": 3, "ineligible": 203, "needs_review": 102})
        self.assertEqual(len({(r["student_id"], r["scholarship_name"]) for r in result["results"]}), 308)

    def test_degree_alias_and_unknown(self):
        self.assertEqual(normalize_degree(" ĐẠI HỌC "), normalize_degree("Cử nhân"))
        self.student.degree = "Unmapped degree"
        self.assertEqual(self.evaluate()["checks"][0]["status"], "unknown")

    def test_wrong_degree_fails_despite_other_unknowns(self):
        self.student.degree = "Tiến sĩ"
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
        self.assertEqual(self.evaluate(policy=policy)["status"], "needs_review")
        # Synthetic complete policy tests the decision branch, not real NUS coverage.
        policy.coverage_complete = True
        self.assertEqual(self.evaluate(policy=policy)["status"], "eligible")

    def test_fabricated_extraction_cannot_produce_ineligible(self):
        record = self.record.model_copy(deep=True)
        record.country.evidence_quote = "Fabricated quote"
        self.student.degree = "Tiến sĩ"
        self.assertEqual(self.evaluate(record=record)["status"], "needs_review")

    def test_unverified_rule_cannot_fail_student(self):
        policy = self.policy.model_copy(deep=True)
        policy.rules[0].evidence_quote = "Fabricated rule evidence"
        self.student.degree = "Tiến sĩ"
        self.assertEqual(self.evaluate(policy=policy)["status"], "needs_review")

    def test_numeric_threshold_and_scale(self):
        record = self.record.model_copy(deep=True)
        quote = "GPA minimum 3.2 on a 4.0 scale."
        record.eligibility.gpa_requirement.value = "3.2 / 4.0"
        record.eligibility.gpa_requirement.evidence_quote = quote
        rule = Rule(id="test_gpa", label="GPA", student_field="gpa", operator="minimum", expected=3.2, gpa_scale=4.0, scholarship_field="eligibility.gpa_requirement", evidence_quote=quote, note="Synthetic threshold for tests")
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
        for patch in ({"ielts": 10}, {"gpa": -1}, {"gpa": 5, "gpa_scale": 4}, {"gpa": True}):
            with self.assertRaises(ValidationError):
                StudentProfile.model_validate(self.student.model_dump() | patch)

    def test_evaluation_does_not_mutate_inputs(self):
        before = copy.deepcopy(self.student.model_dump())
        self.evaluate()
        self.assertEqual(before, self.student.model_dump())


if __name__ == "__main__":
    unittest.main()
