"""Three-valued eligibility over source-backed atomic rules and AND/OR groups."""

import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path

from agents.verification import verify_scholarship
from scholarship_extractor import Scholarship
from scholarship_extractor.rules import (
    Rule, ScholarshipPolicy, StudentProfile, evaluate_groups, normalize_degree, student_value, application_context,
)
from scholarship_extractor.validation import validate_rule_evidence, validate_scholarship, validate_student
from scholarship_extractor.review import REASON_TYPE_LABELS, REVIEW_STAGE_LABELS
from scholarship_extractor.assessment import (
    build_progress, build_review_summary, count_deadline_alert_pairs, count_review_stages, decide, evidence_reasons,
    validate_decision_summary,
)
from scholarship_extractor.checklists import assemble_checklists, link_deadline_findings

ROOT = Path(__file__).resolve().parents[1]


def evaluate_rule(student, record, document, rule):
    actual = student_value(student, rule.student_field)
    application = application_context(student, rule.student_field)
    validation_status, validation_reason = validate_rule_evidence(rule, record, document)
    _, profile_validation = validate_student(student.model_dump())
    missing = actual is None or isinstance(actual, str) and not actual.strip()
    problem = next((item for item in profile_validation["fields"]
                    if item["field"] == rule.student_field and item["requires_review"]), None)
    result = {
        "rule_id": rule.id, "label": rule.label, "condition_type": rule.condition_type,
        "operator": rule.operator, "status": "unknown", "student_field": rule.student_field,
        "student_value": actual, "expected": rule.expected, "evidence_quote": rule.evidence_quote,
        "evidence_span": rule.evidence_span, "validation_status": validation_status,
        "evidence_validation_status": validation_status,
        "student_validation_status": "not_applicable" if rule.student_field is None else problem["status"] if problem else "missing" if missing else "verified",
        "application_context": application,
        "reason": validation_reason, "reason_types": [],
    }
    if rule.operator == "manual":
        result["reason_types"] = [rule.review_reason or "manual_assessment"]
        if validation_status in {"quote_not_found", "missing", "value_mismatch", "invalid_date", "invalid_number"}:
            result["reason_types"] = evidence_reasons(validation_status)
        if problem and problem["status"] == "not_submitted":
            result["reason_types"].append("application_not_submitted")
            result["reason"] += " " + problem["reason"]
        elif problem and problem["status"] in {"invalid_date", "invalid_number", "value_mismatch", "schema_invalid"}:
            result["reason_types"].append("student_data_invalid")
            result["reason"] += " " + problem["reason"]
        elif rule.student_field and missing:
            result["reason_types"].append("student_data_missing")
            result["reason"] += f" Hồ sơ còn thiếu {rule.student_field}."
        elif problem:
            result["reason_types"].append("gpa_scale_missing" if rule.student_field == "gpa" and student.gpa_scale is None else "student_data_invalid")
            result["reason"] += " " + problem["reason"]
        return result
    if validation_status != "verified":
        result["reason_types"] = evidence_reasons(validation_status)
        if problem and problem["status"] == "not_submitted":
            result["reason_types"].append("application_not_submitted")
        elif missing:
            result["reason_types"].append("student_data_missing")
        elif problem:
            result["reason_types"].append("student_data_invalid")
        return result
    if missing:
        if problem and problem["status"] == "not_submitted":
            result["reason"] = problem["reason"]
            result["reason_types"] = ["application_not_submitted"]
            return result
        result["reason"] = ("Chưa khai bậc học muốn ứng tuyển; bổ sung target_degree, không suy từ current_degree."
                            if rule.student_field == "target_degree" else "Hồ sơ chưa cung cấp dữ liệu cho tiêu chí này.")
        result["reason_types"] = ["degree_semantics_unverified" if rule.student_field == "target_degree" else "student_data_missing"]
        return result
    if problem:
        result["validation_status"] = problem["status"]
        result["reason"] = problem["reason"]
        result["reason_types"] = ["student_data_invalid"]
        return result
    expected = rule.expected
    if rule.student_field == "target_degree":
        actual_normalized, expected = normalize_degree(actual), normalize_degree(expected)
        if actual_normalized not in {"bachelor", "master", "phd"}:
            result["reason"] = "Bậc học chưa được chuẩn hóa."
            result["reason_types"] = ["degree_unrecognized"]
            return result
        actual = actual_normalized
    if rule.student_field == "gpa" and student.gpa_scale != rule.gpa_scale:
        result["student_validation_status"] = "semantic_unverified"
        result["reason"] = "Thiếu hoặc không khớp thang GPA; không tự quy đổi."
        result["reason_types"] = ["gpa_scale_mismatch"]
        return result
    numeric = lambda value: type(value) in {int, float}
    if rule.operator in {"minimum", "maximum", "between"}:
        if not numeric(actual):
            result["validation_status"] = "invalid_number"
            result["student_validation_status"] = "invalid_number"
            result["reason"] = "Giá trị hồ sơ phải là số, không nhận bool hoặc chuỗi."
            result["reason_types"] = ["student_data_invalid"]
            return result
        if rule.operator == "between":
            passed = expected[0] <= actual <= expected[1]
        else:
            passed = actual >= expected if rule.operator == "minimum" else actual <= expected
    elif rule.operator in {"before", "on_or_before"}:
        try:
            submitted, deadline = date.fromisoformat(actual), date.fromisoformat(expected)
        except (ValueError, TypeError):
            result["validation_status"] = "invalid_date"
            result["student_validation_status"] = "invalid_date"
            result["reason"] = "Ngày phải hợp lệ theo YYYY-MM-DD."
            result["reason_types"] = ["student_data_invalid"]
            return result
        passed = submitted < deadline if rule.operator == "before" else submitted <= deadline
    else:
        reference = expected[0] if isinstance(expected, list) else expected
        if type(actual) is not type(reference) and not (numeric(actual) and numeric(reference)):
            result["validation_status"] = "value_mismatch"
            result["student_validation_status"] = "value_mismatch"
            result["reason"] = "Kiểu dữ liệu hồ sơ không khớp luật; không tự ép kiểu."
            result["reason_types"] = ["student_data_invalid"]
            return result
        if rule.operator == "equals":
            passed = actual == expected
        elif rule.operator == "not_equals":
            passed = actual != expected
        elif rule.operator == "in":
            passed = actual in expected
        elif rule.operator == "not_in":
            passed = actual not in expected
        else:
            raise ValueError("Unsupported operator")
    result["status"] = "pass" if passed else "fail"
    result["reason"] = "Đáp ứng mệnh đề đã xác minh." if passed else "Không đáp ứng mệnh đề đã xác minh."
    result["reason_types"] = ["requirement_met" if passed else "requirement_not_met"]
    return result


def build_review_details(checks, policy, decision, validation, as_of=None):
    groups = {"passed": [], "failed": [], "insufficient_information": []}
    names = {"pass": "passed", "fail": "failed", "unknown": "insufficient_information"}
    for check in checks:
        groups[names[check["status"]]].append({
            key: check[key] for key in ("rule_id", "label", "condition_type", "validation_status", "reason", "reason_types")
        })
    progress = build_progress(checks, policy, decision, validation, as_of)
    mandatory = [check for check in checks if check["condition_type"] == "mandatory"]
    assessed = sum(check["status"] != "unknown" for check in mandatory)
    return {
        "criteria_groups": groups,
        "evidence_completeness": progress["policy_progress"]["status"],
        "assessment_completeness": "complete" if assessed == len(mandatory) and policy.coverage_complete else "partial" if assessed else "insufficient",
        "review_blockers": decision["reason_codes"] if decision["status"] == "needs_review" else [],
        "review_summary": build_review_summary(policy, checks, decision, as_of),
        **progress,
    }


def evaluate_eligibility(student, record, document, policy, as_of=None):
    """as_of only drives past-deadline warnings; it never changes a rule status or decision."""
    as_of = as_of or date.today()
    checks = [evaluate_rule(student, record, document, rule) for rule in policy.rules]
    verification = verify_scholarship(record, document)
    validation = validate_scholarship(record.model_dump(mode="json"), document)
    link_deadline_findings(record, policy, validation)
    _, profile_validation = validate_student(student.model_dump())
    identity_valid = record.name.value == policy.scholarship_name and any(
        item["field"] == "name" and item["status"] == "verified" for item in validation["fields"]
    )
    if not identity_valid:
        for check in checks:
            check.update(status="unknown", validation_status="semantic_unverified",
                         evidence_validation_status="semantic_unverified",
                         reason="Tên học bổng hoặc bằng chứng định danh chưa khớp.",
                         reason_types=["scholarship_identity_mismatch"])
    decision = decide(policy, checks, identity_valid=identity_valid, quote_review_required=verification["requires_review"])
    status, reason = decision["status"], decision["reason"]
    validate_decision_summary(status, policy.coverage_complete, decision)
    return {
        "student_id": student.id, "student_name": student.name, "scholarship_name": policy.scholarship_name,
        "student_data_origin": student.data_origin,
        "source_file": policy.source_file, "status": status, "reason": reason, "checks": checks,
        "coverage_complete": policy.coverage_complete, "action": "manual_review" if status == "needs_review" else None,
        "root_group": policy.root_group, "group_results": decision["group_results"],
        "decision": {key: value for key, value in decision.items() if key != "group_results"},
        "validation": validation, "student_validation": profile_validation,
        **build_review_details(checks, policy, decision, validation, as_of),
    }


def invalid_profile_result(payload, policy, report):
    return {
        "student_id": str(payload.get("id", "unknown")) if isinstance(payload, dict) else "unknown",
        "student_name": str(payload.get("name", "unknown")) if isinstance(payload, dict) else "unknown",
        "scholarship_name": policy.scholarship_name, "source_file": policy.source_file,
        "status": "needs_review", "reason": "Hồ sơ không đúng schema; chưa đánh giá điều kiện.",
        "checks": [], "coverage_complete": policy.coverage_complete, "action": "manual_review",
        "root_group": policy.root_group, "group_results": [], "student_validation": report,
        "evidence_completeness": "insufficient",
        "assessment_completeness": "insufficient",
        "profile_progress": {"status": "invalid", "total": None, "usable": None,
                             "display": "Hồ sơ sai schema; chưa tính tiến độ", "fields": report["fields"]},
        "policy_progress": {"status": "not_evaluated", "coverage_complete": policy.coverage_complete,
                            "display": "Chưa đối chiếu policy do hồ sơ sai schema"},
        "criteria_groups": {"passed": [], "failed": [], "insufficient_information": []},
        "verification_checklist": [{"task_id": "profile:schema", "owner": "student", "action_type": "correct_or_verify_data",
                                    "rule_id": "__profile__", "rule_ids": [], "field": None,
                                    "priority": "blocking", "blocks_current_decision": True,
                                    "reason_types": ["student_data_invalid"],
                                    "action": "Sửa các trường schema_invalid trong student_validation rồi đánh giá lại."}],
        "review_blockers": ["student_data_invalid"],
        "review_summary": {"stage": "profile_data_invalid", "label": REVIEW_STAGE_LABELS["profile_data_invalid"],
                           "submission_state": "invalid", "submission_label": "Hồ sơ sai schema; chưa đọc được lịch nộp",
                           "unresolved_condition_ids": [], "unresolved_deadline_ids": [], "deadline_alerts": []},
    }


def evaluate_profile_payload(payload, record, document, policy, as_of=None):
    student, validation = validate_student(payload)
    if student is None:
        return invalid_profile_result(payload, policy, validation)
    return evaluate_eligibility(student, record, document, policy, as_of)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def run(students_path, scholarships_path, policies_path, source_dir, as_of=None):
    as_of = as_of or date.today()
    students = load_json(students_path)
    records = [Scholarship.model_validate(item) for item in load_json(scholarships_path)]
    policies = [ScholarshipPolicy.model_validate(item) for item in load_json(policies_path)]
    if not isinstance(students, list) or not students or not records or not policies:
        raise ValueError("Inputs must be nonempty lists")
    ids = [row.get("id") if isinstance(row, dict) else None for row in students]
    if any(not isinstance(key, str) or not key.strip() for key in ids) or len(set(ids)) != len(ids):
        raise ValueError("Student IDs must be nonempty and unique")
    by_name = {record.name.value: record for record in records}
    if None in by_name or len(by_name) != len(records) or len({policy.scholarship_name for policy in policies}) != len(policies):
        raise ValueError("Scholarship names must be present and unique")
    if set(by_name) != {policy.scholarship_name for policy in policies}:
        raise ValueError("Each scholarship must have one matching policy")
    results = []
    for policy in policies:
        source = (source_dir / policy.source_file).resolve()
        if not source.is_relative_to(source_dir.resolve()):
            raise ValueError("Source must be inside source directory")
        document = source.read_text(encoding="utf-8-sig")
        for payload in students:
            results.append(evaluate_profile_payload(payload, by_name[policy.scholarship_name], document, policy, as_of))
    counts = Counter(row["status"] for row in results)
    policy_tasks = assemble_checklists(results)
    return {
        "schema_version": "3.1",
        "policy_tasks": policy_tasks,
        "inputs": {"students": str(students_path), "scholarships": str(scholarships_path), "policies": str(policies_path)},
        "assumptions": ["Không mặc định degree là bậc học đích", "Không suy dữ liệu từ tên/highlights", "Không tự đặt ngưỡng GPA/IELTS"],
        "summary": {"students": len(students), "scholarships": len(records), "comparisons": len(results),
                    **{key: counts[key] for key in ("eligible", "ineligible", "needs_review")}},
        "as_of_date": as_of.isoformat(),
        "deadline_alert_pairs": count_deadline_alert_pairs(results),
        "review_breakdown": count_review_stages(results),
        "review_stage_labels": REVIEW_STAGE_LABELS,
        "reason_type_labels": REASON_TYPE_LABELS, "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--students", type=Path, default=ROOT / "dataset/student_profile/students_mock_data.json")
    parser.add_argument("--scholarships", type=Path, default=ROOT / "data/processed/scholarships.json")
    parser.add_argument("--policies", type=Path, default=ROOT / "data/rules/scholarship_rules.json")
    parser.add_argument("--source-dir", type=Path, default=ROOT / "dataset")
    parser.add_argument("--output", type=Path, default=ROOT / "data/processed/eligibility_results.json")
    parser.add_argument("--as-of", type=date.fromisoformat, help="YYYY-MM-DD used for past-deadline warnings; defaults to today")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".json" or args.output.resolve() in {p.resolve() for p in (args.students, args.scholarships, args.policies)}:
        parser.error("Output must be a separate JSON file")
    try:
        report = run(args.students, args.scholarships, args.policies, args.source_dir, args.as_of)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Eligibility engine failed: {exc}\n")
    print(json.dumps(report["summary"], ensure_ascii=False))
    print(json.dumps({"needs_review": report["review_breakdown"], "as_of_date": report["as_of_date"],
                      "deadline_alert_pairs": report["deadline_alert_pairs"]}, ensure_ascii=False))
    print(f"Saved report to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
