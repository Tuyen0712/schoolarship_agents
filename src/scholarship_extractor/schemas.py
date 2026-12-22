"""Pydantic v2 schema based on the five documents in dataset/."""

from typing import Annotated, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StrictBool, StringConstraints, WithJsonSchema, model_validator


NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
VerbatimQuote = Annotated[str, StringConstraints(min_length=1)]
T = TypeVar("T")
# Structured Outputs does not support format="uri"; retain local HttpUrl validation.
SourceUrl = Annotated[HttpUrl, WithJsonSchema({"type": "string", "pattern": "^https?://", "maxLength": 2083})]


class DocumentModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Evidence(DocumentModel, Generic[T]):
    value: T | None = Field(description="Giá trị được nguồn nêu rõ; thiếu thông tin dùng null.")
    evidence_quote: VerbatimQuote | None = Field(
        description="Câu hoặc dòng có nhãn được copy nguyên văn từ tài liệu; thiếu thông tin dùng null."
    )

    @model_validator(mode="after")
    def check_null_pair(self) -> "Evidence[T]":
        if (self.value is None) != (self.evidence_quote is None):
            raise ValueError("value and evidence_quote must both be null or both be present")
        if self.evidence_quote is not None and not self.evidence_quote.strip():
            raise ValueError("evidence_quote must not be blank")
        return self


class Eligibility(DocumentModel):
    audience: Evidence[NonEmptyText] = Field(description="Đối tượng được đăng ký.")
    requirements: Evidence[NonEmptyText] = Field(
        description="Điều kiện tuyển chọn, gia hạn và nghĩa vụ; giữ nguyên các ngoại lệ."
    )
    gpa_requirement: Evidence[NonEmptyText] = Field(
        description="GPA đầu vào hoặc ghi chú không công bố; không dùng GPA gia hạn thay thế."
    )
    ielts_requirement: Evidence[NonEmptyText] = Field(
        description="Yêu cầu IELTS hoặc ghi chú không công bố; không tự suy đoán điểm."
    )


class Deadline(DocumentModel):
    stage: Literal["university_application", "scholarship_application", "supporting_documents"] | None = Field(description="Loại mốc được nguồn xác định rõ; không rõ thì null, không đoán.")
    date_text: NonEmptyText = Field(description="Ngày hoặc khoảng thời gian của đúng sự kiện này, giữ cách viết trong nguồn.")
    time_text: NonEmptyText | None = Field(description="Giờ trong nguồn, không nêu thì null.")
    timezone: NonEmptyText | None = Field(description="Múi giờ trong nguồn, không tự suy từ quốc gia.")
    note: NonEmptyText | None = Field(description="Phạm vi áp dụng hoặc ghi chú cần xác minh của mốc này.")
    application_status: Literal["open", "closed"] | None = Field(
        default=None, description="Trạng thái nguồn ghi nhận tại thời điểm thu thập, KHÔNG phải trạng thái hiện tại. Không nêu rõ thì null; không suy từ ngày hạn. Được hỗ trợ bởi evidence_quote của mốc."
    )
    verification_required: StrictBool = Field(
        default=False, description="Cờ xử lý do hệ thống xác định, không phải dữ kiện nguồn: true khi cần xác minh, false khi không; không dùng null."
    )
    verification_note: NonEmptyText | None = Field(
        default=None, description="Việc cần xác minh, không phải dữ kiện mới về học bổng; không cần ghi chú thì null."
    )
    evidence_quote: VerbatimQuote = Field(description="Câu hoặc dòng nguồn copy nguyên văn cho riêng mốc này.")

    @model_validator(mode="after")
    def validate_quote(self):
        if not self.evidence_quote.strip():
            raise ValueError("Deadline evidence_quote must not be blank")
        # Workflow annotations only. Never infer a source fact, stage, date or timezone.
        reasons = []
        if self.stage is None:
            reasons.append("Cần xác minh loại hồ sơ áp dụng cho mốc này.")
        if self.application_status is not None:
            reasons.append("Cần xác minh trạng thái mở đơn trên trang chính thức.")
        if reasons:
            self.verification_required = True
            if self.verification_note is None:
                self.verification_note = " ".join(reasons)
        elif self.verification_note is not None:
            self.verification_required = True
        if self.verification_required and self.verification_note is None:
            raise ValueError("verification_required=true needs a verification_note")
        return self


class Deadlines(Evidence[Annotated[list[Deadline], Field(min_length=1)]]):
    """One structured item per event, plus the original overall deadline quote."""


class Scholarship(DocumentModel):
    """Exactly eight top-level fields; missing source values must be explicit nulls."""

    name: Evidence[NonEmptyText] = Field(description="Tên học bổng.")
    provider: Evidence[NonEmptyText] = Field(description="Đơn vị cấp và đơn vị tham gia.")
    country: Evidence[NonEmptyText] = Field(description="Quốc gia theo tài liệu nguồn.")
    study_level: Evidence[NonEmptyText] = Field(
        description="Bậc học, hình thức, thời lượng và ngoại lệ được nêu trong nguồn."
    )
    benefits: Evidence[NonEmptyText] = Field(
        description="Quyền lợi, tiền tệ, chu kỳ chi trả và các khoản không được hỗ trợ."
    )
    eligibility: Eligibility = Field(description="Đối tượng và các yêu cầu của học bổng.")
    deadlines: Deadlines = Field(
        description="Mỗi mốc một đối tượng có quote riêng; giữ ngày, giờ, múi giờ, phạm vi và ghi chú xác minh."
    )
    source_url: Evidence[SourceUrl] = Field(description="URL nguồn được ghi trong tài liệu.")
