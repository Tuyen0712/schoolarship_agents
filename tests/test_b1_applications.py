"""Application dates, readable actions and scholarship-scoped policy work queues."""

import copy
from datetime import date
import json
from pathlib import Path
import unittest

from agents.eligibility_engine import evaluate_eligibility, evaluate_rule, run
from scholarship_extractor import Scholarship
from scholarship_extractor.rules import ScholarshipPolicy, StudentProfile, student_value
from scholarship_extractor.validation import validate_student
from scholarship_extractor.checklists import assemble_checklists, hydrate_policy_tasks
from scholarship_extractor.recommendations import EligibilityResult

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


class ApplicationsTests(unittest.TestCase):
    def setUp(self):
        self.policy = ScholarshipPolicy.model_validate(read("data/rules/scholarship_rules.json")[3])
        self.record = Scholarship.model_validate(read("examples/scholarships.json")[3])
        self.source = (ROOT / "dataset" / self.policy.source_file).read_text(encoding="utf-8-sig")
        self.rule = next(rule for rule in self.policy.rules if rule.unit == "date")
        self.path = self.rule.student_field

    def student(self, **event):
        return StudentProfile(id="test", name="Test", target_degree="master",
                              applications={"scholarship_4_chalmers": {"application_deadline": event}})

    def check(self, student):
        return evaluate_rule(student, self.record, self.source, self.rule)

    def test_planned_date_never_becomes_actual_submission(self):
        student = self.student(status="planned", planned_submission_at="2027-01-10")
        self.assertIsNone(student_value(student, self.path))
        check = self.check(student)
        self.assertEqual(check["status"], "unknown")
        self.assertEqual(check["student_validation_status"], "not_submitted")
        self.assertIn("application_not_submitted", check["reason_types"])
        self.assertNotIn("student_data_missing", check["reason_types"])

    def test_not_started_is_not_a_failed_deadline(self):
        check = self.check(self.student(status="not_started"))
        self.assertEqual(check["status"], "unknown")
        self.assertEqual(check["student_validation_status"], "not_submitted")

    def test_submitted_status_requires_actual_date(self):
        check = self.check(self.student(status="submitted", planned_submission_at="2027-01-10"))
        self.assertEqual(check["student_validation_status"], "missing")
        self.assertIsNone(check["student_value"])

    def test_date_status_contradiction_is_invalid_not_fail(self):
        check = self.check(self.student(status="planned", submitted_at="2026-12-19"))
        self.assertEqual(check["student_validation_status"], "value_mismatch")
        self.assertEqual(check["status"], "unknown")

    def test_date_validation_and_timezone(self):
        for value in ("2027-02-30", "2027-01-10T12:00:00"):
            with self.subTest(value=value):
                check = self.check(self.student(status="submitted", submitted_at=value))
                self.assertEqual(check["student_validation_status"], "invalid_date")
        check = self.check(self.student(status="submitted", submitted_at="2026-12-19T12:00:00+07:00"))
        self.assertEqual(check["student_validation_status"], "verified")

    def test_other_scholarship_date_and_legacy_field_are_not_reused(self):
        student = StudentProfile(id="s", name="s", facts={"application_deadline": "2026-12-19"},
            applications={"scholarship_1_nus": {"application_deadline": {"status": "submitted", "submitted_at": "2026-12-19"}}})
        self.assertIsNone(student_value(student, self.path))
        self.assertEqual(self.check(student)["student_validation_status"], "missing")

    def test_checklist_uses_labels_and_planning_action(self):
        result = evaluate_eligibility(self.student(status="planned", planned_submission_at="2027-01-10"), self.record, self.source, self.policy, date(2026, 12, 20))
        task = next(task for task in result["verification_checklist"] if task["field"] == self.path)
        self.assertEqual(task["action_type"], "plan_submission")
        self.assertNotIn("applications.", task["action"])
        self.assertNotIn("facts.", task["action"])
        self.assertEqual(result["profile_progress"]["not_submitted"], 1)
        self.assertEqual(sum(result["profile_progress"][key] for key in ("usable", "missing", "invalid", "unverified", "not_submitted")), result["profile_progress"]["total"])

    def test_deadline_source_and_rule_tasks_merge_with_consistent_priority(self):
        result = evaluate_eligibility(self.student(), self.record, self.source, self.policy)
        tasks = [task for task in result["verification_checklist"] if task["action_type"] == "verify_deadline"]
        self.assertEqual(len(tasks), 1)
        self.assertTrue(tasks[0]["blocks_current_decision"])
        self.assertIn("deadlines.value[0].stage", tasks[0]["fields"])
        self.assertIn("deadlines.value[0].current_application_status", tasks[0]["fields"])

    def test_shared_tasks_preserve_each_students_blocking_status(self):
        first = evaluate_eligibility(self.student(), self.record, self.source, self.policy)
        second_student = self.student().model_copy(update={"id": "second", "target_degree": "phd"})
        second = evaluate_eligibility(second_student, self.record, self.source, self.policy)
        rows = [first, second]
        shared = assemble_checklists(rows)
        coverage = [task for task in shared if task["task"]["action_type"] == "confirm_coverage"]
        self.assertEqual(len(coverage), 1)
        self.assertEqual(coverage[0]["linked_assessment_count"], 2)
        self.assertEqual(coverage[0]["blocking_student_ids"], ["test"])
        self.assertFalse(any(task.get("scope") == "policy" for row in rows for task in row["verification_checklist"]))
        restored = hydrate_policy_tasks(second, shared)
        self.assertFalse(any(task["blocks_current_decision"] for task in restored["verification_checklist"]))
        EligibilityResult.model_validate(restored)

    def test_personal_manual_assessment_is_not_shared(self):
        policy = ScholarshipPolicy.model_validate(read("data/rules/scholarship_rules.json")[4])
        record = Scholarship.model_validate(read("examples/scholarships.json")[4])
        source = (ROOT / "dataset" / policy.source_file).read_text(encoding="utf-8-sig")
        row = evaluate_eligibility(StudentProfile(id="s", name="s", target_degree="bachelor"), record, source, policy)
        shared = assemble_checklists([row])
        self.assertTrue(any(task["action_type"] == "assess_student_condition" for task in row["verification_checklist"]))
        self.assertFalse(any(task["task"]["action_type"] == "assess_student_condition" for task in shared))

    def test_full_offline_report_contract_and_shared_coverage(self):
        report = run(ROOT / "dataset/student_profile/students_mock_data.json", ROOT / "examples/scholarships.json",
                     ROOT / "data/rules/scholarship_rules.json", ROOT / "dataset")
        self.assertEqual(report["schema_version"], "3.1")
        self.assertEqual(len(report["results"]), 308)
        self.assertEqual(sum(task["task"]["action_type"] == "confirm_coverage" for task in report["policy_tasks"]), 10)
        for row in report["results"]:
            EligibilityResult.model_validate(hydrate_policy_tasks(row, report["policy_tasks"]))

    def test_bad_shared_reference_is_rejected(self):
        row = evaluate_eligibility(self.student(), self.record, self.source, self.policy)
        shared = assemble_checklists([row])
        row["policy_task_refs"][0]["task_id"] = "not-real"
        with self.assertRaises(ValueError):
            hydrate_policy_tasks(row, shared)


if __name__ == "__main__":
    unittest.main()
