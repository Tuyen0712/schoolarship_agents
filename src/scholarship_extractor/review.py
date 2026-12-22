"""Review detail models shared by the rule engine and recommendation inputs."""

from typing import Literal

from pydantic import Field

from .schemas import DocumentModel, NonEmptyText


ReasonType = Literal[
    "requirement_met", "requirement_not_met", "student_data_missing",
    "requirement_unspecified", "manual_assessment", "program_scope_unverified",
    "application_status_unverified", "submission_history_missing",
    "evidence_unverified", "scholarship_identity_mismatch",
    "gpa_scale_missing", "gpa_scale_mismatch", "degree_unrecognized",
    "coverage_incomplete",
    "degree_semantics_unverified", "student_data_invalid", "validation_incomplete",
    "source_scope_unverified",
    "source_data_missing", "evidence_quote_missing", "evidence_value_mismatch", "evidence_semantics_unverified",
    "mandatory_conditions_unresolved", "mandatory_conditions_failed", "mandatory_conditions_met",
    "application_not_submitted",
]

REASON_TYPE_LABELS = {
    "requirement_met": "Đã đáp ứng điều kiện",
    "requirement_not_met": "Chưa đáp ứng điều kiện",
    "student_data_missing": "Thiếu dữ liệu hồ sơ sinh viên",
    "requirement_unspecified": "Nguồn hoặc bộ luật chưa có ngưỡng để so sánh",
    "manual_assessment": "Cần đánh giá thủ công điều kiện định tính",
    "program_scope_unverified": "Chưa xác minh phạm vi chương trình",
    "application_status_unverified": "Chưa xác minh trạng thái mở đơn",
    "submission_history_missing": "Chưa có thông tin nộp hồ sơ thực tế",
    "evidence_unverified": "Bằng chứng trích xuất chưa được xác minh",
    "scholarship_identity_mismatch": "Tên học bổng không khớp bộ luật",
    "gpa_scale_missing": "Thiếu thang GPA",
    "gpa_scale_mismatch": "Thang GPA không khớp",
    "degree_unrecognized": "Bậc học chưa được chuẩn hóa",
    "coverage_incomplete": "Bộ luật chưa bao phủ toàn bộ điều kiện",
    "degree_semantics_unverified": "Chưa xác nhận bậc học đích",
    "student_data_invalid": "Dữ liệu hồ sơ sai schema hoặc chưa hợp lệ",
    "validation_incomplete": "Một số trường chưa được xác minh đầy đủ",
    "source_scope_unverified": "Nguồn chưa xác định đầy đủ phạm vi áp dụng hoặc danh sách đối tượng",
    "source_data_missing": "Thiếu dữ liệu trích xuất cần cho luật",
    "evidence_quote_missing": "Quote không khớp nguyên văn nguồn",
    "evidence_value_mismatch": "Giá trị hoặc toán tử không khớp bằng chứng",
    "evidence_semantics_unverified": "Chưa xác minh được ngữ nghĩa bằng chứng",
    "mandatory_conditions_unresolved": "Cây điều kiện bắt buộc còn chưa xác định",
    "mandatory_conditions_failed": "Cây điều kiện bắt buộc không đạt",
    "mandatory_conditions_met": "Cây điều kiện bắt buộc đã đạt",
    "application_not_submitted": "Chưa nộp hoặc đang lên kế hoạch nộp; không đồng nghĩa không đủ điều kiện",
}

# Secondary labels for needs_review only; they never replace eligible/ineligible/needs_review.
ReviewStage = Literal["conditions_met_pending_deadline", "awaiting_reviewer", "needs_profile_data",
                      "profile_data_invalid", "source_unverified"]
SubmissionState = Literal["submitted", "partly_submitted", "not_submitted", "missing", "invalid", "not_applicable"]

REVIEW_STAGE_LABELS = {
    "conditions_met_pending_deadline": "Đạt các điều kiện đã kiểm tra, chờ xác minh hạn nộp",
    "awaiting_reviewer": "Hồ sơ đủ dữ liệu để đối chiếu, chờ người rà soát",
    "needs_profile_data": "Hồ sơ còn thiếu dữ liệu hoặc dữ liệu chưa so sánh được",
    "profile_data_invalid": "Hồ sơ có dữ liệu sai hoặc mâu thuẫn cần sửa",
    "source_unverified": "Nguồn hoặc bằng chứng của bộ luật cần xác minh",
}

SUBMISSION_STATE_LABELS = {
    "submitted": "Đã khai nộp mọi mốc; chưa xác minh đúng hạn",
    "partly_submitted": "Đã nộp một số mốc, các mốc còn lại chưa nộp",
    "not_submitted": "Chưa nộp hoặc đang lên kế hoạch",
    "missing": "Thiếu thông tin nộp của ít nhất một mốc",
    "invalid": "Lịch nộp có dữ liệu sai hoặc mâu thuẫn",
    "not_applicable": "Bộ luật không có mốc nộp bắt buộc",
}


class DeadlineAlert(DocumentModel):
    """A warning based on the stored source deadline; it does not make a student ineligible."""

    rule_id: NonEmptyText
    field: NonEmptyText
    closing_date: NonEmptyText
    declared_status: Literal["not_started", "planned"] | None = None
    message: NonEmptyText


class ReviewSummary(DocumentModel):
    stage: ReviewStage
    label: NonEmptyText
    submission_state: SubmissionState
    submission_label: NonEmptyText
    unresolved_condition_ids: list[str] = Field(default_factory=list)
    unresolved_deadline_ids: list[str] = Field(default_factory=list)
    deadline_alerts: list[DeadlineAlert] = Field(default_factory=list)


class CriterionSummary(DocumentModel):
    rule_id: NonEmptyText
    label: NonEmptyText
    reason: NonEmptyText
    reason_types: list[ReasonType]
    condition_type: str | None = None
    validation_status: str | None = None


class CriteriaGroups(DocumentModel):
    passed: list[CriterionSummary]
    failed: list[CriterionSummary]
    insufficient_information: list[CriterionSummary]


class Completeness(DocumentModel):
    determined: int = Field(ge=0)
    total: int = Field(ge=1)
    ratio: float = Field(ge=0, le=1)
    display: NonEmptyText


class VerificationTask(DocumentModel):
    rule_id: NonEmptyText
    reason_types: list[ReasonType]
    action: NonEmptyText
    task_id: str | None = None
    owner: Literal["student", "policy_reviewer"] | None = None
    action_type: str | None = None
    rule_ids: list[str] = Field(default_factory=list)
    field: str | None = None
    blocks_current_decision: bool = False
    priority: Literal["blocking", "follow_up"] | None = None
    scope: Literal["policy", "student_assessment"] | None = None
    fields: list[str] = Field(default_factory=list)
    details: list[str] = Field(default_factory=list)
