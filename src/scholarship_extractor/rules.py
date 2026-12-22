"""Atomic rules and explicit AND/OR trees. No inferred admission thresholds."""

from typing import Literal
import re

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt, StrictStr, field_validator, model_validator

Scalar = StrictStr | StrictBool | StrictInt | StrictFloat
ConditionType = Literal["mandatory", "selection", "preference", "renewal", "obligation", "informational"]
Operator = Literal["equals", "not_equals", "in", "not_in", "between", "minimum", "maximum", "before", "on_or_before", "manual"]


class RuleModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ApplicationRecord(RuleModel):
    status: Literal["not_started", "planned", "submitted"] | None = None
    submitted_at: StrictStr | None = None
    planned_submission_at: StrictStr | None = None


class StudentProfile(RuleModel):
    id: StrictStr = Field(min_length=1)
    name: StrictStr = Field(min_length=1)
    # Legacy input is accepted for migration only; never used as target_degree.
    degree: StrictStr | None = None
    degree_is_target: StrictBool | None = None
    target_degree: Literal["bachelor", "master", "phd"] | None = None
    current_degree: StrictStr | None = None
    data_origin: Literal["synthetic", "user_provided"] | None = None
    major: StrictStr | None = None
    gpa: StrictFloat | StrictInt | None = None
    gpa_scale: StrictFloat | StrictInt | None = None
    ielts: StrictFloat | StrictInt | None = None
    highlights: StrictStr | None = None
    # Explicit answers only; never derive these from names or highlights.
    facts: dict[str, Scalar | None] = Field(default_factory=dict)
    # Scope by scholarship source stem, then event/rule ID. No shared dates across scholarships.
    applications: dict[str, dict[str, ApplicationRecord]] = Field(default_factory=dict)

    @field_validator("target_degree", mode="before")
    @classmethod
    def canonical_target(cls, value):
        if isinstance(value, str):
            return normalize_degree(value) if value.strip() else None
        return value


class Rule(RuleModel):
    id: StrictStr = Field(min_length=1)
    label: StrictStr = Field(min_length=1)
    condition_type: ConditionType
    student_field: StrictStr | None = None
    operator: Operator
    expected: Scalar | list[Scalar] | None
    gpa_scale: StrictFloat | StrictInt | None = None
    scholarship_field: Literal["name", "provider", "country", "study_level", "benefits", "eligibility.audience", "eligibility.requirements", "eligibility.gpa_requirement", "eligibility.ielts_requirement", "deadlines", "source_url"]
    unit: StrictStr | None = None
    applicability: StrictStr | None = None
    review_reason: Literal["manual_assessment", "requirement_unspecified", "program_scope_unverified", "submission_history_missing", "application_status_unverified", "source_scope_unverified"] | None = None
    evidence_quote: StrictStr = Field(min_length=1)
    evidence_span: StrictStr = Field(min_length=1)
    note: StrictStr = Field(min_length=1)

    @model_validator(mode="after")
    def validate_rule(self):
        if self.operator == "manual" and self.review_reason is None:
            raise ValueError("Manual rules require an explicit review_reason")
        if self.operator != "manual" and self.review_reason is not None:
            raise ValueError("review_reason applies only to manual rules")
        if self.student_field == "target_degree" and self.operator == "equals" and (not isinstance(self.expected, str) or self.expected not in {"bachelor", "master", "phd"}):
            raise ValueError("target_degree rules require canonical degree values")
        if not self.evidence_span.strip() or self.evidence_span not in self.evidence_quote:
            raise ValueError("evidence_span must be a nonblank exact excerpt of evidence_quote")
        if self.student_field is not None:
            direct = {"degree", "target_degree", "current_degree", "major", "gpa", "ielts", "highlights"}
            if self.student_field not in direct and not (
                self.student_field.startswith("facts.") and len(self.student_field.split(".")) == 2
                and self.student_field.split(".")[1]
            ) and not (
                re.fullmatch(r"applications\.[a-z0-9_]+\.[a-z0-9_]+\.submitted_at", self.student_field)
            ):
                raise ValueError("Unknown student field; explicit facts use facts.<name>")
        if self.operator != "manual" and (self.student_field is None or self.expected is None):
            raise ValueError("Automatic rules require a student field and an expected value")
        if self.operator in {"minimum", "maximum"}:
            if type(self.expected) not in {int, float}:
                raise ValueError("Numeric operators require a finite numeric threshold, not bool/string")
            if self.expected < 0:
                raise ValueError("Threshold must be nonnegative")
            if self.student_field == "ielts" and (self.expected > 9 or self.expected * 2 % 1):
                raise ValueError("IELTS threshold must be 0..9 in half bands")
            if self.student_field == "gpa" and (
                self.gpa_scale is None or self.gpa_scale <= 0 or self.expected > self.gpa_scale
            ):
                raise ValueError("GPA threshold needs a valid explicit scale")
        if self.operator in {"in", "not_in"}:
            if not isinstance(self.expected, list) or not self.expected:
                raise ValueError("Membership operators require a nonempty list")
            if len({type(value) for value in self.expected}) != 1:
                raise ValueError("Membership lists must have one scalar type")
        elif self.operator == "between":
            if not isinstance(self.expected, list) or len(self.expected) != 2 or any(type(value) not in {int, float} for value in self.expected):
                raise ValueError("between requires two numeric bounds")
            if self.expected[0] > self.expected[1]:
                raise ValueError("Range bounds must be ordered")
        elif self.operator != "manual" and isinstance(self.expected, list):
            raise ValueError("Scalar operator cannot use a list")
        if self.operator in {"before", "on_or_before"}:
            from datetime import date
            if not isinstance(self.expected, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", self.expected):
                raise ValueError("Date threshold requires YYYY-MM-DD")
            date.fromisoformat(self.expected)
        return self


class RuleGroup(RuleModel):
    id: StrictStr = Field(min_length=1)
    operator: Literal["AND", "OR"]
    members: list[StrictStr] = Field(min_length=1)


class ScholarshipPolicy(RuleModel):
    schema_version: Literal["3.0"] = "3.0"
    scholarship_name: StrictStr
    source_file: StrictStr
    coverage_complete: StrictBool = False
    rules: list[Rule] = Field(min_length=1)
    groups: list[RuleGroup] = Field(min_length=1)
    root_group: StrictStr

    @model_validator(mode="after")
    def validate_tree(self):
        rules = {rule.id: rule for rule in self.rules}
        groups = {group.id: group for group in self.groups}
        if len(rules) != len(self.rules) or len(groups) != len(self.groups) or rules.keys() & groups.keys():
            raise ValueError("Rule and group IDs must be unique")
        if self.root_group not in groups:
            raise ValueError("root_group must reference a group")
        seen = set()

        def visit(node):
            if node in seen:
                raise ValueError("Groups must form a tree: duplicate reference or cycle")
            seen.add(node)
            if node in rules:
                if rules[node].condition_type != "mandatory":
                    raise ValueError("Only mandatory rules belong to the eligibility tree")
            elif node in groups:
                for child in groups[node].members:
                    visit(child)
            else:
                raise ValueError(f"Unknown rule/group reference: {node}")

        visit(self.root_group)
        if not set(groups).issubset(seen):
            raise ValueError("Unreachable rule group")
        if {rule.id for rule in self.rules if rule.condition_type == "mandatory"} != seen & rules.keys():
            raise ValueError("Every mandatory rule must occur exactly once in the tree")
        return self


def combine(operator: str, statuses: list[str]) -> str:
    if not statuses or any(status not in {"pass", "fail", "unknown"} for status in statuses):
        raise ValueError("Group needs valid nonempty child statuses")
    if operator == "AND":
        return "fail" if "fail" in statuses else "pass" if all(s == "pass" for s in statuses) else "unknown"
    if operator == "OR":
        return "pass" if "pass" in statuses else "fail" if all(s == "fail" for s in statuses) else "unknown"
    raise ValueError("Unknown group operator")


def evaluate_groups(policy: ScholarshipPolicy, checks: list[dict]) -> tuple[str, list[dict]]:
    states = {check["rule_id"]: check["status"] for check in checks}
    if len(states) != len(checks) or set(states) != {rule.id for rule in policy.rules}:
        raise ValueError("Checks must cover each policy rule exactly once")
    if any(status not in {"pass", "fail", "unknown"} for status in states.values()):
        raise ValueError("Invalid rule status")
    groups = {group.id: group for group in policy.groups}
    report = []

    def walk(node):
        if node in states:
            return states[node]
        group = groups[node]
        status = combine(group.operator, [walk(child) for child in group.members])
        report.append({**group.model_dump(), "status": status})
        return status

    return walk(policy.root_group), report


def normalize_degree(value: str) -> str:
    value = " ".join(value.casefold().split())
    return {"đại học": "bachelor", "cử nhân": "bachelor", "undergraduate": "bachelor",
            "thạc sĩ": "master", "tiến sĩ": "phd", "doctorate": "phd"}.get(value, value)


def student_value(student: StudentProfile, field: str | None):
    if field is None:
        return None
    if field.startswith("facts."):
        return student.facts.get(field.split(".", 1)[1])
    if field.startswith("applications."):
        _, scholarship_key, event_key, attribute = field.split(".")
        entry = student.applications.get(scholarship_key, {}).get(event_key)
        return getattr(entry, attribute) if entry is not None else None
    if field == "target_degree":
        return student.target_degree
    return getattr(student, field)


def application_context(student: StudentProfile, field: str | None):
    if not field or not field.startswith("applications."):
        return None
    _, scholarship_key, event_key, _ = field.split(".")
    entry = student.applications.get(scholarship_key, {}).get(event_key)
    return {"scholarship_key": scholarship_key, "event_key": event_key,
            **(entry.model_dump() if entry else {"status": None, "submitted_at": None, "planned_submission_at": None})}
