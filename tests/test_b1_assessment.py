"""B1.3/B1.4 regression tests: guards, provenance, progress and action ownership."""

import copy
import json
from pathlib import Path
import unittest

from pydantic import ValidationError

from agents.eligibility_engine import evaluate_eligibility, evaluate_profile_payload, evaluate_rule
from scholarship_extractor import Scholarship
from scholarship_extractor.rules import ScholarshipPolicy, StudentProfile
from scholarship_extractor.assessment import build_progress, decide, validate_decision_summary
from scholarship_extractor.recommendations import EligibilityResult

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


class AssessmentTests(unittest.TestCase):
    def setUp(self):
        fixture = read("data/evaluation/fixtures/demo.json")
        self.record = Scholarship.model_validate(fixture["scholarship"])
        self.policy = ScholarshipPolicy.model_validate(fixture["policy"])
        self.source = fixture["document"]
        self.student = StudentProfile(id="test", name="Test", target_degree="master")

    def evaluate(self, student=None):
        return evaluate_eligibility(student or self.student, self.record, self.source, self.policy)

    def test_complete_profile_never_promotes_coverage(self):
        self.policy.coverage_complete = False
        result = self.evaluate()
        self.assertEqual(result["profile_progress"]["status"], "complete")
        self.assertEqual(result["status"], "needs_review")
        self.assertFalse(self.policy.coverage_complete)
        self.assertFalse(result["policy_progress"]["coverage_complete"])
        self.assertEqual(result["review_blockers"], ["coverage_incomplete"])
        self.assertTrue(next(task for task in result["verification_checklist"] if task["task_id"] == "policy:coverage")["blocks_current_decision"])

    def test_failed_requirement_can_decide_with_incomplete_coverage(self):
        self.policy.coverage_complete = False
        result = self.evaluate(StudentProfile(id="test", name="Test", target_degree="bachelor"))
        self.assertEqual(result["status"], "ineligible")
        self.assertEqual(result["review_blockers"], [])
        self.assertEqual(result["decision"]["supporting_rule_ids"], ["target_degree"])
        self.assertFalse(any(task["blocks_current_decision"] for task in result["verification_checklist"]))

    def test_missing_profile_has_owned_action_and_no_fail(self):
        result = self.evaluate(StudentProfile(id="test", name="Test", current_degree="master"))
        self.assertEqual(result["status"], "needs_review")
        self.assertEqual(result["profile_progress"]["missing"], 1)
        task = next(t for t in result["verification_checklist"] if t["task_id"] == "profile:target_degree")
        self.assertEqual(task["owner"], "student")
        self.assertTrue(task["blocks_current_decision"])
        self.assertEqual(result["decision"]["supporting_rule_ids"], [])

    def test_report_contract_accepts_new_progress(self):
        result = self.evaluate()
        parsed = EligibilityResult.model_validate(result)
        self.assertEqual(parsed.status, "eligible")
        self.assertEqual(parsed.policy_progress["status"], "complete")

    def test_consumer_rejects_tampered_coverage(self):
        result = self.evaluate()
        result["coverage_complete"] = False
        with self.assertRaises(ValidationError):
            EligibilityResult.model_validate(result)

    def test_consumer_rejects_unverified_determined_check(self):
        result = self.evaluate()
        result["checks"][0]["evidence_validation_status"] = "semantic_unverified"
        with self.assertRaises(ValidationError):
            EligibilityResult.model_validate(result)

    def test_consumer_rejects_inconsistent_reason_codes(self):
        result = self.evaluate()
        result["decision"]["reason_codes"] = ["mandatory_conditions_failed"]
        with self.assertRaises(ValidationError):
            EligibilityResult.model_validate(result)

    def test_identity_error_produces_policy_task(self):
        self.record.name.value = "Wrong scholarship"
        result = self.evaluate()
        self.assertEqual(result["status"], "needs_review")
        self.assertEqual(result["review_blockers"], ["scholarship_identity_mismatch"])
        self.assertEqual(next(t for t in result["verification_checklist"] if t["task_id"] == "policy:identity")["owner"], "policy_reviewer")

    def test_unrelated_fabricated_quote_blocks_eligible(self):
        self.record.country.value = "Something"
        self.record.country.evidence_quote = "Fabricated quote"
        result = self.evaluate()
        self.assertEqual(result["status"], "needs_review")
        self.assertEqual(result["review_blockers"], ["evidence_quote_missing"])
        self.assertTrue(any(t["blocks_current_decision"] and t["action_type"] == "verify_source_field" for t in result["verification_checklist"]))

    def test_evidence_mismatch_has_specific_code_and_missing_profile_code(self):
        rule = self.policy.rules[0].model_copy(update={"expected": "bachelor"})
        check = evaluate_rule(StudentProfile(id="test", name="Test"), self.record, self.source, rule)
        self.assertEqual(check["status"], "unknown")
        self.assertIn("evidence_value_mismatch", check["reason_types"])
        self.assertIn("student_data_missing", check["reason_types"])

    def test_schema_invalid_profile_has_no_fabricated_progress(self):
        result = evaluate_profile_payload({"id": "test", "name": "Test", "ielts": True}, self.record, self.source, self.policy)
        self.assertEqual(result["profile_progress"]["status"], "invalid")
        self.assertIsNone(result["profile_progress"]["total"])
        self.assertEqual(result["policy_progress"]["status"], "not_evaluated")
        self.assertEqual(result["verification_checklist"][0]["owner"], "student")
        self.assertTrue(result["verification_checklist"][0]["blocks_current_decision"])
        EligibilityResult.model_validate(result)

    def test_false_is_usable_data_and_fields_are_deduplicated(self):
        result = self.evaluate()
        check = result["checks"][0] | {"student_field": "facts.flag", "student_value": False, "status": "fail"}
        duplicate = dict(check, rule_id="second")
        progress = build_progress([check, duplicate], self.policy, result["decision"], {"fields": []})
        self.assertEqual(progress["profile_progress"]["total"], 1)
        self.assertEqual(progress["profile_progress"]["usable"], 1)
        self.assertFalse(any(t["action_type"] == "provide_data" for t in progress["verification_checklist"]))

    def test_or_witness_excludes_unresolved_alternative(self):
        base = self.policy.model_dump()
        base["rules"].append(dict(base["rules"][0], id="alternative"))
        base["groups"][0] = {"id": "eligibility", "operator": "OR", "members": ["target_degree", "alternative"]}
        policy = ScholarshipPolicy.model_validate(base)
        first = self.evaluate()["checks"][0]
        second = dict(first, rule_id="alternative", status="unknown", student_value=None, student_validation_status="missing")
        decision = decide(policy, [first, second], identity_valid=True, quote_review_required=False)
        self.assertEqual(decision["status"], "eligible")
        self.assertEqual(decision["supporting_rule_ids"], ["target_degree"])
        self.assertEqual(decision["unresolved_rule_ids"], [])
        progress = build_progress([first, second], policy, decision, {"fields": []})
        self.assertFalse(any(t["blocks_current_decision"] for t in progress["verification_checklist"]))

    def test_or_fail_requires_all_alternatives(self):
        base = self.policy.model_dump()
        base["rules"].append(dict(base["rules"][0], id="alternative"))
        base["groups"][0] = {"id": "eligibility", "operator": "OR", "members": ["target_degree", "alternative"]}
        policy = ScholarshipPolicy.model_validate(base)
        first = self.evaluate(StudentProfile(id="test", name="Test", target_degree="bachelor"))["checks"][0]
        second = dict(first, rule_id="alternative")
        decision = decide(policy, [first, second], identity_valid=True, quote_review_required=False)
        self.assertEqual(decision["status"], "ineligible")
        self.assertEqual(set(decision["supporting_rule_ids"]), {"target_degree", "alternative"})

    def test_progress_tasks_are_unique_and_nonmandatory_not_counted(self):
        raw = read("data/rules/scholarship_rules.json")[1]
        policy = ScholarshipPolicy.model_validate(raw)
        record = Scholarship.model_validate(read("examples/scholarships.json")[1])
        source = (ROOT / "dataset" / policy.source_file).read_text(encoding="utf-8-sig")
        result = evaluate_eligibility(self.student, record, source, policy)
        ids = [task["task_id"] for task in result["verification_checklist"]]
        self.assertEqual(len(ids), len(set(ids)))
        fields = [entry["field"] for entry in result["profile_progress"]["fields"]]
        self.assertNotIn("facts.academic_merit", fields)
        self.assertFalse(any(task.get("field", "") and task["field"].endswith(".timezone") for task in result["verification_checklist"]))
        EligibilityResult.model_validate(result)


if __name__ == "__main__":
    unittest.main()
