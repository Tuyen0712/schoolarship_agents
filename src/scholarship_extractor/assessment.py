"""Decision invariants, observable decision support and actionable progress reports."""

from datetime import date
import re

from .rules import evaluate_groups
from .checklists import profile_label
from .review import REVIEW_STAGE_LABELS, SUBMISSION_STATE_LABELS

BAD_EVIDENCE = {"quote_not_found", "value_mismatch", "invalid_number", "invalid_date", "schema_invalid"}
BAD_PROFILE = {"value_mismatch", "invalid_number", "invalid_date", "schema_invalid"}


def validate_decision_summary(status, coverage_complete, decision):
    for key in ("coverage_complete", "identity_valid", "quote_review_required"):
        if type(decision.get(key)) is not bool:
            raise ValueError("Decision gates must be explicit booleans")
    if decision["coverage_complete"] != coverage_complete or decision.get("status") != status:
        raise ValueError("Decision metadata contradicts assessment/coverage")
    root = decision.get("root_status")
    if root not in {"pass", "fail", "unknown"}:
        raise ValueError("Invalid root decision status")
    expected = "needs_review"
    if decision["identity_valid"]:
        if root == "fail":
            expected = "ineligible"
        elif root == "pass" and coverage_complete and not decision["quote_review_required"]:
            expected = "eligible"
    if status != expected:
        raise ValueError("Decision violates identity, group, coverage or quote guards")
    if status == "eligible":
        codes = ["mandatory_conditions_met"]
    elif status == "ineligible":
        codes = ["mandatory_conditions_failed"]
    elif not decision["identity_valid"]:
        codes = ["scholarship_identity_mismatch"]
    else:
        codes = []
        if root == "unknown":
            codes.append("mandatory_conditions_unresolved")
        if not coverage_complete:
            codes.append("coverage_incomplete")
        if decision["quote_review_required"]:
            codes.append("evidence_quote_missing")
    if decision.get("reason_codes") != codes:
        raise ValueError("Decision reason codes contradict decision guards")


def evidence_reasons(status):
    specific = {
        "missing": "source_data_missing",
        "quote_not_found": "evidence_quote_missing",
        "value_mismatch": "evidence_value_mismatch",
        "invalid_number": "evidence_value_mismatch",
        "invalid_date": "evidence_value_mismatch",
        "semantic_unverified": "evidence_semantics_unverified",
    }
    return ["evidence_unverified", specific.get(status, "evidence_semantics_unverified")]


def decide(policy, checks, *, identity_valid, quote_review_required):
    """A complete profile or high progress never overrides policy coverage."""
    for check in checks:
        if check["status"] in {"pass", "fail"}:
            if (check["evidence_validation_status"] != "verified"
                    or check["student_validation_status"] != "verified"
                    or check["student_value"] is None
                    or check["operator"] == "manual"):
                raise ValueError("A determined criterion requires verified evidence and usable profile data")
    root_status, groups = evaluate_groups(policy, checks)
    states = {check["rule_id"]: check["status"] for check in checks}
    by_group = {group["id"]: group for group in groups}

    def trace(node):
        if node in states:
            return ([], [node]) if states[node] == "unknown" else ([node], [])
        group = by_group[node]
        child_states = [states.get(child, by_group.get(child, {}).get("status")) for child in group["members"]]
        if group["status"] == "unknown":
            pending = []
            for child, state in zip(group["members"], child_states):
                if state == "unknown":
                    pending.extend(trace(child)[1])
            return [], pending
        chosen = group["members"]
        if group["operator"] == "OR" and group["status"] == "pass":
            chosen = [next(child for child, state in zip(chosen, child_states) if state == "pass")]
        elif group["operator"] == "AND" and group["status"] == "fail":
            chosen = [child for child, state in zip(chosen, child_states) if state == "fail"]
        return [rule for child in chosen for rule in trace(child)[0]], []

    supporting, unresolved = trace(policy.root_group)
    blockers = []
    if not identity_valid:
        status = "needs_review"
        blockers.append("scholarship_identity_mismatch")
        supporting = []
    elif root_status == "fail":
        status = "ineligible"
    else:
        if root_status == "unknown":
            blockers.append("mandatory_conditions_unresolved")
        if not policy.coverage_complete:
            blockers.append("coverage_incomplete")
        if quote_review_required:
            blockers.append("evidence_quote_missing")
        status = "needs_review" if blockers else "eligible"
    reasons = {
        "eligible": "Đủ điều kiện theo bộ luật đã xác nhận đầy đủ. Đây là đủ điều kiện để được xét, không phải đã được nhận hoặc chắc chắn được nhận học bổng.",
        "ineligible": "Cây điều kiện bắt buộc không đạt theo bằng chứng và dữ liệu hồ sơ đã đối chiếu.",
        "needs_review": "Chưa thể kết luận; xem các lý do chặn quyết định và checklist hành động.",
    }
    return {
        "status": status, "reason": reasons[status], "root_status": root_status,
        "coverage_complete": policy.coverage_complete, "identity_valid": identity_valid,
        "quote_review_required": quote_review_required,
        "reason_codes": blockers or ["mandatory_conditions_failed" if status == "ineligible" else "mandatory_conditions_met"],
        "supporting_rule_ids": supporting, "unresolved_rule_ids": unresolved,
        "group_results": groups,
    }


def submission_state(checks):
    """Summarize declared submission data only; this never proves a deadline was met."""
    states = [check["student_validation_status"] for check in checks]
    if not states:
        return "not_applicable"
    if any(state in BAD_PROFILE for state in states):
        return "invalid"
    if any(state not in {"verified", "not_submitted"} for state in states):
        return "missing"
    if all(state == "verified" for state in states):
        return "submitted"
    return "not_submitted" if all(state == "not_submitted" for state in states) else "partly_submitted"


def closing_date(expected):
    """Read the last full calendar date of a deadline rule; never invent a missing year."""
    if not isinstance(expected, str):
        return None
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", expected):
            return date.fromisoformat(expected)
        found = re.findall(r"(?<![\d/])(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", expected)
        return date(int(found[-1][2]), int(found[-1][1]), int(found[-1][0])) if found else None
    except ValueError:
        return None


def deadline_alerts(policy, checks, as_of):
    """Warn about past deadlines without a declared submission. Never a reason to fail a student.

    Comparison is by calendar day: the closing day itself is not treated as past.
    """
    if as_of is None:
        return []
    by_id = {check["rule_id"]: check for check in checks}
    alerts = []
    for rule in policy.rules:
        if rule.unit != "date" or rule.condition_type != "mandatory":
            continue
        check = by_id.get(rule.id)
        closing = closing_date(rule.expected)
        if check is None or closing is None or as_of <= closing or check["evidence_validation_status"] in BAD_EVIDENCE:
            continue
        context = check.get("application_context") or {}
        if context.get("status") == "submitted" or context.get("submitted_at") is not None:
            continue
        declared = context.get("status") in {"not_started", "planned"}
        alerts.append({
            "rule_id": rule.id, "field": rule.student_field, "closing_date": closing.isoformat(),
            "declared_status": context.get("status"),
            "message": (f"Mốc “{rule.label}” đã qua hạn {closing.strftime('%d/%m/%Y')} theo tài liệu nguồn; "
                        + ("hồ sơ khai chưa nộp." if declared else "hồ sơ chưa có thông tin đã nộp.")),
        })
    return alerts


def build_review_summary(policy, checks, decision, as_of=None):
    """Secondary label for needs_review results. It never changes the three-way decision."""
    if decision["status"] != "needs_review":
        return None
    date_rules = {rule.id for rule in policy.rules if rule.unit == "date" and rule.condition_type == "mandatory"}
    unresolved = [rule_id for rule_id in decision["unresolved_rule_ids"] if rule_id not in date_rules]
    pending_dates = [rule_id for rule_id in decision["unresolved_rule_ids"] if rule_id in date_rules]
    open_checks = [check for check in checks if check["rule_id"] in unresolved]
    if (not decision["identity_valid"] or decision["quote_review_required"]
            or any(check["operator"] != "manual" and check["evidence_validation_status"] != "verified" for check in open_checks)):
        stage = "source_unverified"
    elif any(check["student_validation_status"] in BAD_PROFILE for check in open_checks):
        stage = "profile_data_invalid"
    elif any(check["student_validation_status"] not in {"verified", "not_applicable"} for check in open_checks):
        stage = "needs_profile_data"
    elif pending_dates and not open_checks:
        # Ignore only unresolved deadlines; every other mandatory branch must still pass.
        without_dates = [{**check, "status": "pass"} if check["rule_id"] in date_rules and check["status"] == "unknown" else check
                         for check in checks]
        stage = "conditions_met_pending_deadline" if evaluate_groups(policy, without_dates)[0] == "pass" else "awaiting_reviewer"
    else:
        stage = "awaiting_reviewer"
    submission = submission_state([check for check in checks if check["rule_id"] in date_rules])
    return {
        "stage": stage, "label": REVIEW_STAGE_LABELS[stage],
        "submission_state": submission, "submission_label": SUBMISSION_STATE_LABELS[submission],
        "unresolved_condition_ids": unresolved, "unresolved_deadline_ids": pending_dates,
        "deadline_alerts": deadline_alerts(policy, checks, as_of),
    }


def count_review_stages(results):
    counts = dict.fromkeys(REVIEW_STAGE_LABELS, 0)
    for row in results:
        if row.get("review_summary"):
            counts[row["review_summary"]["stage"]] += 1
    return counts


def count_deadline_alert_pairs(results):
    return sum(bool((row.get("review_summary") or {}).get("deadline_alerts")) for row in results)


def build_progress(checks, policy, decision, validation, as_of=None):
    mandatory = [check for check in checks if check["condition_type"] == "mandatory"]
    fields = {}
    state_order = {"usable": 0, "not_submitted": 1, "unverified": 2, "missing": 3, "invalid": 4}
    for check in mandatory:
        field = check["student_field"]
        if field is None:
            continue
        validation_state = check["student_validation_status"]
        state = ("usable" if validation_state == "verified" else "not_submitted" if validation_state == "not_submitted" else "missing" if validation_state == "missing"
                 else "invalid" if validation_state in BAD_PROFILE else "unverified")
        entry = fields.setdefault(field, {"field": field, "label": profile_label(field, check["label"]),
                                          "status": state, "rule_ids": [], "application_context": check.get("application_context")})
        if state_order[state] > state_order[entry["status"]]:
            entry["status"] = state
        entry["rule_ids"].append(check["rule_id"])
    counts = {state: sum(item["status"] == state for item in fields.values())
              for state in ("usable", "not_submitted", "missing", "invalid", "unverified")}
    total = len(fields)
    profile = {
        "scope": "unique fields referenced by all mandatory rules, including alternative branches",
        "status": "not_applicable" if not total else "complete" if counts["usable"] == total else "partial" if counts["usable"] else "insufficient",
        "total": total, **counts, "display": f"{counts['usable']}/{total} trường có thể đối chiếu",
        "fields": list(fields.values()),
        "meaning": "Mức sẵn có của dữ liệu, không phải số điều kiện đạt hoặc xác suất nhận học bổng. false vẫn là dữ liệu đã cung cấp.",
    }
    verified = sum(check["evidence_validation_status"] == "verified" for check in mandatory)
    invalid = sum(check["evidence_validation_status"] in BAD_EVIDENCE for check in mandatory)
    pending = len(mandatory) - verified - invalid
    policy_progress = {
        "scope": "evidence for configured mandatory rules; coverage confirmation is separate",
        "status": "complete" if policy.coverage_complete and verified == len(mandatory) else "partial" if verified else "insufficient",
        "mandatory_total": len(mandatory), "evidence_verified": verified,
        "evidence_invalid": invalid, "evidence_pending": pending,
        "manual_mandatory": sum(check["operator"] == "manual" for check in mandatory),
        "coverage_complete": policy.coverage_complete,
        "coverage_status": "confirmed" if policy.coverage_complete else "requires_review",
        "display": f"{verified}/{len(mandatory)} luật bắt buộc có bằng chứng đã xác minh",
    }
    tasks = []
    unresolved = set(decision["unresolved_rule_ids"])
    supporting = set(decision["supporting_rule_ids"])

    def task(key, owner, kind, rule_ids, reason_codes, action, *, field=None, blocking=False, scope=None, detail=None):
        existing = next((item for item in tasks if item["task_id"] == key), None)
        if existing is not None:
            existing["rule_ids"] = list(dict.fromkeys(existing["rule_ids"] + rule_ids))
            existing["reason_types"] = list(dict.fromkeys(existing["reason_types"] + reason_codes))
            if field and field not in existing["fields"]:
                existing["fields"].append(field)
            if detail and detail not in existing["details"]:
                existing["details"].append(detail)
            existing["blocks_current_decision"] |= blocking
            existing["priority"] = "blocking" if existing["blocks_current_decision"] else "follow_up"
            return
        tasks.append({"task_id": key, "owner": owner, "action_type": kind,
                      "rule_id": rule_ids[0] if rule_ids else "__policy__", "rule_ids": rule_ids,
                      "field": field, "reason_types": list(dict.fromkeys(reason_codes)), "action": action,
                      "fields": [field] if field else [], "details": [detail] if detail else [],
                      "scope": scope or ("policy" if owner == "policy_reviewer" else "student_assessment"),
                      "blocks_current_decision": blocking,
                      "priority": "blocking" if blocking else "follow_up"})

    alerts = {alert["field"]: alert for alert in deadline_alerts(policy, checks, as_of)}
    for entry in fields.values():
        if entry["status"] == "usable":
            continue
        blocking = decision["status"] == "needs_review" and bool(unresolved.intersection(entry["rule_ids"]))
        # Data that cannot change this result (failed pair or satisfied OR branch) stays in
        # profile_progress.fields but is not a task. Wrong data is always worth correcting.
        if not blocking and entry["status"] != "invalid":
            continue
        missing = entry["status"] == "missing"
        planned = entry["status"] == "not_submitted"
        label = entry["label"]
        alert = alerts.get(entry["field"])
        if alert is not None:
            task("profile:" + entry["field"], "student", "confirm_past_deadline", entry["rule_ids"],
                 ["application_not_submitted" if planned else "student_data_missing" if missing else "student_data_invalid"],
                 f"{alert['message']} Nếu đã nộp, bổ sung ngày nộp thực tế. Nếu chưa, không lập kế hoạch cho đợt này; kiểm tra lịch đợt sau trên trang chính thức.",
                 field=entry["field"], blocking=blocking)
            continue
        if entry["field"].startswith("applications."):
            action = (f"Lập hoặc cập nhật kế hoạch nộp {label}. Chỉ khai ngày đã nộp sau khi thực sự gửi hồ sơ."
                      if planned else f"{'Bổ sung' if missing else 'Kiểm tra'} trạng thái nộp {label}: chưa nộp, đang lên kế hoạch hoặc đã nộp. Nếu đã nộp, ghi ngày thực tế; ngày dự định được lưu riêng.")
        else:
            action = f"{'Bổ sung' if missing else 'Kiểm tra và sửa'} thông tin về {label}."
        task("profile:" + entry["field"], "student", "plan_submission" if planned else "provide_data" if missing else "correct_or_verify_data",
             entry["rule_ids"], ["application_not_submitted" if planned else "student_data_missing" if missing else "student_data_invalid"],
             action,
             field=entry["field"], blocking=blocking)
    for check in mandatory:
        rule_id = check["rule_id"]
        if check["status"] == "unknown" and (check["operator"] == "manual" or check["evidence_validation_status"] != "verified"):
            rule = next(rule for rule in policy.rules if rule.id == rule_id)
            codes = [code for code in check["reason_types"] if code not in {"student_data_missing", "student_data_invalid", "application_not_submitted", "submission_history_missing"}]
            personal = rule.review_reason == "manual_assessment" and check["evidence_validation_status"] not in BAD_EVIDENCE
            # Shared policy tasks are kept for every student; personal assessments only when they matter here.
            if personal and not (decision["status"] == "needs_review" and rule_id in unresolved):
                continue
            if rule.unit == "date":
                action = f"Xác minh loại hồ sơ, hạn chính thức và múi giờ cho mốc: {check['label']}. Lưu nguồn xác nhận để dùng chung cho các sinh viên."
            else:
                action = (f"Đánh giá minh chứng của sinh viên cho điều kiện: {check['label']}." if personal else
                          f"Xác minh yêu cầu và phạm vi áp dụng của điều kiện: {check['label']} trên nguồn chính thức.")
            task(("assessment:" if personal else "policy:deadline:" if rule.unit == "date" else "policy:") + rule_id,
                 "policy_reviewer", "assess_student_condition" if personal else "verify_deadline" if rule.unit == "date" else "verify_condition",
                 [rule_id], codes or ["validation_incomplete"], action,
                 scope="student_assessment" if personal else "policy",
                 blocking=decision["status"] == "needs_review" and rule_id in unresolved)
        elif check["status"] == "fail" and rule_id in supporting:
            task("failed:" + rule_id, "student", "review_failed_requirement", [rule_id], ["requirement_not_met"],
                 f"Kiểm tra điều kiện chưa đạt: {check['label']}. Nếu dữ liệu đã thay đổi, cập nhật hồ sơ và đánh giá lại; không tự đổi kết luận.")
    for item in validation.get("fields", []):
        if item.get("requires_review"):
            related = item.get("related_rule_ids", [])
            if related:
                for rule_id in related:
                    label = next(rule.label for rule in policy.rules if rule.id == rule_id)
                    task("policy:deadline:" + rule_id, "policy_reviewer", "verify_deadline", [rule_id], ["validation_incomplete"],
                         f"Xác minh loại hồ sơ, hạn chính thức và múi giờ cho mốc: {label}. Lưu nguồn xác nhận để dùng chung cho các sinh viên.",
                         field=item["field"], detail=item["reason"],
                         blocking=decision["status"] == "needs_review" and (rule_id in unresolved or item["status"] == "quote_not_found"))
                continue
            task("source:" + item["field"], "policy_reviewer", "verify_source_field", [], ["validation_incomplete"],
                 item["reason"], field=item["field"],
                 blocking=decision["status"] == "needs_review" and item["status"] == "quote_not_found")
    if not policy.coverage_complete:
        task("policy:coverage", "policy_reviewer", "confirm_coverage", [], ["coverage_incomplete"],
             "Rà soát toàn bộ yêu cầu chính thức và phiên bản policy trước khi xác nhận coverage_complete; không tự bật theo tiến độ.",
             blocking="coverage_incomplete" in decision["reason_codes"])
    if not decision["identity_valid"]:
        task("policy:identity", "policy_reviewer", "verify_identity", [], ["scholarship_identity_mismatch"],
             "Đối chiếu tên học bổng, tài liệu nguồn và policy trước khi dùng kết quả.", blocking=True)
    tasks.sort(key=lambda item: (not item["blocks_current_decision"], item["owner"], item["task_id"]))
    return {"profile_progress": profile, "policy_progress": policy_progress, "verification_checklist": tasks}
