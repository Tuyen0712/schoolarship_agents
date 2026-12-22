"""Readable task labels and one shared policy work queue per report."""

import copy
import re


def profile_label(field, check_label):
    labels = {
        "target_degree": "bậc học bạn muốn ứng tuyển", "gpa": "điểm GPA", "ielts": "điểm IELTS",
        "facts.citizenship": "quốc tịch", "facts.full_time": "hình thức học toàn thời gian",
        "facts.work_hours": "số giờ làm việc có minh chứng", "facts.duration_years": "thời lượng chương trình",
        "facts.tuition_fee_liable": "diện đóng học phí", "facts.kth_first_choice": "nguyện vọng thứ nhất tại KTH",
        "facts.application_fee_paid": "tình trạng nộp phí xét tuyển KTH",
        "facts.nus_bachelor_applied": "tình trạng đăng ký cử nhân NUS", "facts.transfer_student": "diện chuyển trường",
        "facts.chalmers_first_year_applied": "tình trạng đăng ký năm đầu thạc sĩ Chalmers",
        "facts.oxford_offer": "thư mời học Oxford", "facts.financial_need": "nhu cầu hỗ trợ tài chính",
        "facts.intends_return_home": "dự định trở về sau tốt nghiệp", "facts.program_is_medicine": "chương trình dự tuyển có thuộc Y khoa không",
        "facts.outside_eu_eea": "diện quốc tịch ngoài EU/EEA", "facts.outside_eu_eea_efta": "diện quốc tịch ngoài EU/EEA/EFTA",
        "facts.kth_program_eligible": "chương trình KTH có thuộc danh mục đủ điều kiện không",
        "facts.si_program_eligible": "chương trình SI có thuộc danh mục đủ điều kiện không",
        "facts.work_experience": "kinh nghiệm làm việc", "facts.leadership": "minh chứng lãnh đạo",
    }
    if field.startswith("applications."):
        event = field.split(".")[2]
        names = {"supporting_documents": "hồ sơ chứng minh", "university_application": "hồ sơ tuyển sinh",
                 "scholarship_application": "hồ sơ học bổng", "ucas_application": "hồ sơ UCAS",
                 "unclassified_deadline": "hồ sơ của mốc cần xác minh", "application_deadline": "hồ sơ ứng tuyển"}
        return names.get(event, "hồ sơ ứng tuyển")
    return labels.get(field, check_label.lower())


def link_deadline_findings(record, policy, validation):
    """Link by the source date text, not by assuming LLM array order is stable."""
    for finding in validation.get("fields", []):
        match = re.match(r"deadlines\.value\[(\d+)\]", finding["field"])
        if match:
            index = int(match[1])
            items = record.deadlines.value or []
            if index < len(items):
                text = items[index].date_text
                finding["related_rule_ids"] = [rule.id for rule in policy.rules
                    if rule.unit == "date" and text in rule.evidence_span]
        elif finding["field"] == "deadlines":
            finding["related_rule_ids"] = [rule.id for rule in policy.rules if rule.unit == "date"]


def assemble_checklists(results):
    """Move policy-scoped tasks out of pair results; retain per-pair blocking references."""
    shared = {}
    for row in results:
        personal, refs = [], []
        for task in row.get("verification_checklist", []):
            if task.get("scope") != "policy":
                personal.append(task)
                continue
            key = row["source_file"] + "::" + task["task_id"]
            if key not in shared:
                content = copy.deepcopy(task)
                content["task_id"] = key
                content.pop("blocks_current_decision", None)
                content.pop("priority", None)
                shared[key] = {"task_id": key, "source_file": row["source_file"],
                               "scholarship_name": row["scholarship_name"], "task": content,
                               "linked_student_ids": [], "blocking_student_ids": []}
            item = shared[key]
            for property_name in ("rule_ids", "reason_types", "fields", "details"):
                item["task"][property_name] = sorted(set(item["task"].get(property_name, [])) | set(task.get(property_name, [])))
            if row["student_id"] not in item["linked_student_ids"]:
                item["linked_student_ids"].append(row["student_id"])
            blocking = task["blocks_current_decision"]
            if blocking and row["student_id"] not in item["blocking_student_ids"]:
                item["blocking_student_ids"].append(row["student_id"])
            refs.append({"task_id": key, "blocks_current_decision": blocking})
        row["verification_checklist"] = personal
        row["policy_task_refs"] = refs
    for item in shared.values():
        item["linked_assessment_count"] = len(item["linked_student_ids"])
        item["blocking_assessment_count"] = len(item["blocking_student_ids"])
        item["priority"] = "blocking" if item["blocking_student_ids"] else "follow_up"
    return sorted(shared.values(), key=lambda item: (not item["blocking_assessment_count"], item["source_file"], item["task_id"]))


def hydrate_policy_tasks(row, policy_tasks):
    """Resolve references for LLM 2 without assigning another student's blocking flag."""
    result = copy.deepcopy(row)
    by_id = {item["task_id"]: item for item in policy_tasks}
    if len(by_id) != len(policy_tasks):
        raise ValueError("Duplicate shared policy task IDs")
    for ref in row.get("policy_task_refs", []):
        item = by_id.get(ref["task_id"])
        if item is None or item["source_file"] != row["source_file"] or row["student_id"] not in item["linked_student_ids"]:
            raise ValueError("Missing or mismatched shared policy task")
        if ref["blocks_current_decision"] != (row["student_id"] in item["blocking_student_ids"]):
            raise ValueError("Policy task blocking flag does not match assessment")
        task = copy.deepcopy(item["task"])
        task["blocks_current_decision"] = ref["blocks_current_decision"]
        task["priority"] = "blocking" if ref["blocks_current_decision"] else "follow_up"
        result.setdefault("verification_checklist", []).append(task)
    return result
