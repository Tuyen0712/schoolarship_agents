"""Typed inputs and Structured Outputs contract for the second LLM."""

from typing import Literal

from pydantic import Field, StrictFloat, StrictInt, StrictStr, model_validator

from .schemas import DocumentModel, NonEmptyText
from .review import CriteriaGroups, Completeness, ReasonType, ReviewSummary, VerificationTask
from .rules import ConditionType, Scalar, RuleGroup, combine
from .assessment import validate_decision_summary

EligibilityStatus = Literal["eligible", "ineligible", "needs_review"]
CheckStatus = Literal["pass", "fail", "unknown"]
Value = Scalar | None


class EligibilityCheck(DocumentModel):
    rule_id: NonEmptyText
    label: NonEmptyText
    status: CheckStatus
    student_field: NonEmptyText | None
    student_value: Value
    expected: Value | list[Scalar]
    evidence_quote: NonEmptyText
    reason: NonEmptyText
    reason_types: list[ReasonType] = Field(default_factory=list)
    condition_type: ConditionType | None = None
    operator: str | None = None
    evidence_span: str | None = None
    validation_status: str | None = None
    evidence_validation_status: str | None = None
    student_validation_status: str | None = None
    application_context: dict | None = None


class GroupResult(RuleGroup):
    status: CheckStatus


class EligibilityResult(DocumentModel):
    student_id: NonEmptyText
    student_name: NonEmptyText
    student_data_origin: Literal["synthetic", "user_provided"] | None = None
    scholarship_name: NonEmptyText
    source_file: NonEmptyText
    status: EligibilityStatus
    reason: NonEmptyText
    checks: list[EligibilityCheck]
    coverage_complete: bool
    action: str | None
    # Optional only for reading historical engine reports; new runs always provide these.
    criteria_groups: CriteriaGroups | None = None
    completeness: Completeness | None = None
    verification_checklist: list[VerificationTask] = Field(default_factory=list)
    review_blockers: list[ReasonType] = Field(default_factory=list)
    evidence_completeness: Literal["complete", "partial", "insufficient"] | None = None
    assessment_completeness: Literal["complete", "partial", "insufficient"] | None = None
    root_group: str | None = None
    group_results: list[GroupResult] = Field(default_factory=list)
    validation: dict | None = None
    student_validation: dict | None = None
    decision: dict | None = None
    profile_progress: dict | None = None
    policy_progress: dict | None = None
    policy_task_refs: list[dict] = Field(default_factory=list)
    review_summary: ReviewSummary | None = None

    @model_validator(mode="after")
    def validate_decision(self):
        if self.review_summary is not None and self.status != "needs_review":
            raise ValueError("review_summary applies only to needs_review")
        if self.decision is not None:
            validate_decision_summary(self.status, self.coverage_complete, self.decision)
            for check in self.checks:
                if check.status in {"pass", "fail"} and (check.evidence_validation_status != "verified" or check.student_validation_status != "verified" or check.student_value is None or check.operator == "manual"):
                    raise ValueError("Determined check lacks verified evidence or usable profile data")
        if len({check.rule_id for check in self.checks}) != len(self.checks):
            raise ValueError("Duplicate rule IDs")
        if not self.checks:
            if self.status != "needs_review" or not self.student_validation or self.student_validation.get("schema_status") != "schema_invalid":
                raise ValueError("Empty checks require a schema-invalid profile and needs_review")
            return self
        if self.group_results:
            groups = {group.id: group for group in self.group_results}
            checks = {check.rule_id: check for check in self.checks}
            if len(groups) != len(self.group_results) or groups.keys() & checks.keys() or self.root_group not in groups:
                raise ValueError("Invalid group IDs/root")
            seen = set()

            def walk(node):
                if node in seen:
                    raise ValueError("Repeated group reference or cycle")
                seen.add(node)
                if node in checks:
                    if checks[node].condition_type != "mandatory":
                        raise ValueError("Nonmandatory rule in eligibility tree")
                    return checks[node].status
                if node not in groups:
                    raise ValueError("Missing group member")
                group = groups[node]
                state = combine(group.operator, [walk(child) for child in group.members])
                if state != group.status:
                    raise ValueError("Group status contradicts children")
                return state

            state = walk(self.root_group)
            if self.decision is not None and self.decision["root_status"] != state:
                raise ValueError("Decision root contradicts evaluated groups")
            if not set(groups).issubset(seen) or {check.rule_id for check in self.checks if check.condition_type == "mandatory"} != seen & checks.keys():
                raise ValueError("Incomplete eligibility tree")
            if self.status == "eligible" and (not self.coverage_complete or state != "pass"):
                raise ValueError("Eligible decision contradicts mandatory group")
            if self.status == "ineligible" and state != "fail":
                raise ValueError("Ineligible decision needs a failed mandatory group")
            return self
        if self.root_group is not None:
            raise ValueError("Missing group results")
        if self.status == "eligible" and (
            not self.coverage_complete or any(check.status != "pass" for check in self.checks)
        ):
            raise ValueError("Eligible decision contradicts checks or coverage")
        if self.status == "ineligible" and not any(check.status == "fail" for check in self.checks):
            raise ValueError("Ineligible decision requires a failed check")
        return self


class CheckExplanation(DocumentModel):
    rule_id: NonEmptyText
    status: CheckStatus
    explanation: NonEmptyText


class Suggestion(DocumentModel):
    text: NonEmptyText
    # These are references, not proof that the prose is semantically correct.
    based_on_rule_ids: list[NonEmptyText] = Field(min_length=1)
    profile_fields: list[Literal["degree", "target_degree", "current_degree", "degree_is_target", "facts", "applications", "major", "gpa", "gpa_scale", "ielts", "highlights"]]


class ScholarshipRecommendation(DocumentModel):
    scholarship_name: NonEmptyText
    eligibility_status: EligibilityStatus
    explanation: NonEmptyText
    check_explanations: list[CheckExplanation] = Field(min_length=1)
    suggestions: list[Suggestion] = Field(min_length=1)


class StudentRecommendations(DocumentModel):
    student_id: NonEmptyText
    recommendations: list[ScholarshipRecommendation] = Field(min_length=1)
