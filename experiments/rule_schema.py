"""Output contract shared by every agent configuration. Contains no gold data."""

from hashlib import sha256
import json
from pathlib import Path
from typing import Literal

from scholarship_extractor.schemas import DocumentModel

HERE = Path(__file__).resolve().parent
CATALOG_PATH = HERE / "field_catalog.json"


class ExtractedRule(DocumentModel):
    id: str
    description: str
    condition_type: Literal["mandatory", "selection", "preference", "renewal", "obligation", "informational"]
    field: str
    operator: Literal["equals", "not_equals", "in", "not_in", "between", "minimum", "maximum", "manual"]
    values: list[str]
    gpa_scale: float | None
    evidence_quote: str


class ExtractedGroup(DocumentModel):
    id: str
    operator: Literal["AND", "OR"]
    members: list[str]


class RuleExtraction(DocumentModel):
    rules: list[ExtractedRule]
    groups: list[ExtractedGroup]
    root_group: str


class FeedbackReply(DocumentModel):
    feedback_id: str
    decision: Literal["accepted", "rejected"]
    reason: str


class Revision(DocumentModel):
    """The Extractor answers every piece of feedback before it returns the revised rules."""

    replies: list[FeedbackReply]
    extraction: RuleExtraction


class QuotedReply(FeedbackReply):
    evidence_quote: str


class RevisionForCritic(DocumentModel):
    """Like Revision, but every answer to the Critic must point at the document."""

    replies: list[QuotedReply]
    extraction: RuleExtraction


class ReadCondition(DocumentModel):
    condition: str
    applies_when: str


class ClauseReading(DocumentModel):
    clause_number: int
    kind: Literal["requirement", "selection", "after_award", "information"]
    conditions: list[ReadCondition]


class ConditionInventory(DocumentModel):
    clauses: list[ClauseReading]


class ConditionCheck(DocumentModel):
    condition_id: str
    rule_ids: list[str]
    correct: bool
    problem: str


class FeedbackReview(DocumentModel):
    feedback_id: str
    verdict: Literal["resolved", "withdrawn", "still_open"]
    explanation: str


class CriticIssue(DocumentModel):
    issue_type: Literal["missing_condition", "wrong_field", "wrong_operator_or_value", "wrong_condition_type",
                        "wrong_logic", "over_interpretation", "unsupported_rule"]
    rule_ids: list[str]
    evidence_quote: str
    explanation: str
    suggestion: str


class CriticReport(DocumentModel):
    condition_checks: list[ConditionCheck]
    reviews: list[FeedbackReview]
    issues: list[CriticIssue]


def load_catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))["fields"]


def catalog_text(catalog: dict) -> str:
    lines = []
    for name, entry in catalog.items():
        allowed = f" Giá trị: {', '.join(entry['allowed'])}." if entry.get("allowed") else ""
        lines.append(f"- {name} ({entry['type']}): {entry['description']}{allowed}")
    lines.append("- other: điều kiện không khớp trường nào ở trên; dùng operator manual.")
    return "\n".join(lines)


def text_hash(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()
