"""Folders of drafts and the list of approved scholarships. Only approved ones reach students."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import unicodedata

from experiments.rule_schema import RuleExtraction, text_hash
from scholarship_admin.pipeline import discussion_of, field_text, review_points, shown_value
from scholarship_admin.trust import LEVELS, render_trust
from scholarship_extractor.schemas import Scholarship

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FOLDER = ROOT / "data" / "catalog"
OPERATORS = {"equals": "=", "not_equals": "≠", "in": "thuộc", "not_in": "không thuộc", "minimum": "≥", "maximum": "≤", "between": "trong khoảng",
             "manual": "cần người xác nhận"}


class CatalogError(ValueError):
    """The request cannot be done; the message is shown to the admin."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def make_id(text: str) -> str:
    plain = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")[:60].strip("-")


class Catalog:
    def __init__(self, folder: Path = DEFAULT_FOLDER):
        self.folder = folder
        self.approved_path = folder / "approved.json"

    def draft_folder(self, scholarship_id: str) -> Path:
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", scholarship_id):
            raise CatalogError("Mã học bổng chỉ gồm chữ thường không dấu, số, gạch ngang hoặc gạch dưới")
        return self.folder / "drafts" / scholarship_id

    def write(self, path: Path, data) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)

    def drafts(self) -> list[dict]:
        return [self.load(path.parent.name) for path in sorted((self.folder / "drafts").glob("*/draft.json"))]

    def load(self, scholarship_id: str) -> dict:
        path = self.draft_folder(scholarship_id) / "draft.json"
        if not path.exists():
            raise CatalogError(f"Không có bản nháp: {scholarship_id}")
        try:
            draft = json.loads(path.read_text(encoding="utf-8-sig"))
            # The admin may edit this file by hand, so its shape is checked every time.
            draft["extraction"] = RuleExtraction.model_validate(draft["extraction"]).model_dump(mode="json")
            if draft["scholarship"] is not None:
                draft["scholarship"] = Scholarship.model_validate(draft["scholarship"]).model_dump(mode="json")
        except (ValueError, KeyError) as exc:
            raise CatalogError(f"File {path} bị sai cấu trúc sau khi sửa: {exc}") from exc
        if text_hash(draft["document"]) != draft["document_sha256"]:
            raise CatalogError("Phần document trong bản nháp đã bị sửa. Chỉ sửa extraction và scholarship; muốn đổi nguồn thì chạy add lại")
        return draft

    def save_draft(self, scholarship_id: str, result: dict, source: dict, lines: list[str]) -> dict:
        folder = self.draft_folder(scholarship_id)
        draft = {"id": scholarship_id, "status": "draft", "created_at": now(), "source": source, "document_sha256": text_hash(result["document"]), **result}
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "source.txt").write_text("\n".join(f"{number}: {line}" for number, line in enumerate(lines, 1)) + "\n", encoding="utf-8")
        self.write(folder / "draft.json", draft)
        (folder / "review.md").write_text(render_review(draft), encoding="utf-8")
        return draft

    def approved(self) -> list[dict]:
        return json.loads(self.approved_path.read_text(encoding="utf-8")) if self.approved_path.exists() else []

    def approve(self, scholarship_id: str, *, approved_by: str, accept_warnings: bool, source_checked: bool = False) -> dict:
        draft = self.load(scholarship_id)
        if draft.get("submitted") and not source_checked:
            raise CatalogError("Học bổng này do sinh viên gửi. Xem mục \"Độ tin cậy của nguồn\" (lệnh show), tự tìm trang chính thức của đơn vị cấp, "
                               "chắc chắn là thật rồi thêm --source-checked")
        points = review_points(draft)
        if points["errors"]:
            raise CatalogError("Chưa duyệt được, cần sửa draft.json:\n- " + "\n- ".join(points["errors"]))
        if points["warnings"] and not accept_warnings:
            raise CatalogError(f"Còn {len(points['warnings'])} điểm cần xem (lệnh show). Đã xem và đồng ý thì thêm --accept-warnings")
        record = {"id": scholarship_id, "approved_at": now(), "approved_by": approved_by, "source": draft["source"], "scholarship": draft["scholarship"],
                  "rules": draft["extraction"]["rules"], "groups": draft["extraction"]["groups"], "root_group": draft["extraction"]["root_group"],
                  "admin_fields": draft.get("admin_fields", {}), "short_texts": draft.get("short_texts", {}),
                  "quote_translations": draft.get("quote_translations", {}), "milestones": draft.get("milestones", []), "accepted_warnings": points["warnings"]}
        self.write(self.approved_path, sorted([item for item in self.approved() if item["id"] != scholarship_id] + [record], key=lambda item: item["id"]))
        self.set_status(scholarship_id, draft, "approved")
        return record

    def set_status(self, scholarship_id: str, draft: dict, status: str) -> None:
        self.write(self.draft_folder(scholarship_id) / "draft.json", {**draft, "status": status})

    def set_fields(self, scholarship_id: str, fields: dict[str, str]) -> dict:
        draft = self.load(scholarship_id)
        draft["admin_fields"] = {**draft.get("admin_fields", {}), **fields}
        self.set_status(scholarship_id, draft, "draft")
        return draft

    def set_milestones(self, scholarship_id: str, texts: list[str]) -> dict:
        """Other dates students must not miss, written as "15/01/2027=Nộp hồ sơ vào trường". Replaces the previous list."""
        milestones = []
        for text in texts:
            day, _, title = (part.strip() for part in text.partition("="))
            try:
                datetime.strptime(day, "%d/%m/%Y")
            except ValueError as exc:
                raise CatalogError('--milestone viết dạng "15/01/2027=Nộp hồ sơ vào trường"') from exc
            if not 3 <= len(title) <= 200:
                raise CatalogError("Tên mốc cần dài từ 3 đến 200 ký tự")
            milestones.append({"date": day, "title": title})
        draft = self.load(scholarship_id)
        draft["milestones"] = milestones
        self.set_status(scholarship_id, draft, "draft")
        return draft

    def change_rule(self, scholarship_id: str, rule_id: str, action: str) -> dict:
        """Two safe corrections: let a person decide this condition, or remove it."""
        draft = self.load(scholarship_id)
        extraction = draft["extraction"]
        rule = next((item for item in extraction["rules"] if item["id"] == rule_id), None)
        if rule is None:
            raise CatalogError(f"Không có luật {rule_id}. Xem mã luật bằng lệnh show")
        if action == "manual":
            rule.update(operator="manual", values=[], gpa_scale=None)
        else:
            extraction["rules"].remove(rule)
            empty = {rule_id}
            while empty:
                for group in extraction["groups"]:
                    group["members"] = [member for member in group["members"] if member not in empty]
                empty = {group["id"] for group in extraction["groups"] if not group["members"] and group["id"] != extraction["root_group"]}
                extraction["groups"] = [group for group in extraction["groups"] if group["id"] not in empty]
        self.set_status(scholarship_id, draft, "draft")
        return draft

    def set_text(self, scholarship_id: str, rule_id: str, text: str) -> dict:
        """Correct the sentence shown to students. The condition Python checks and its quote stay the same."""
        text = " ".join(text.split())
        if not 5 <= len(text) <= 250:
            raise CatalogError("Câu hiện cho sinh viên cần dài từ 5 đến 250 ký tự")
        draft = self.load(scholarship_id)
        if rule_id not in {rule["id"] for rule in draft["extraction"]["rules"]}:
            raise CatalogError(f"Không có luật {rule_id}. Xem mã luật bằng lệnh show")
        draft["short_texts"] = {**draft.get("short_texts", {}), rule_id: text}
        self.set_status(scholarship_id, draft, "draft")
        return draft

    def reject(self, scholarship_id: str, reason: str) -> None:
        reason = " ".join(reason.split())
        if not 5 <= len(reason) <= 300:
            raise CatalogError("Lý do cần dài từ 5 đến 300 ký tự")
        self.withdraw(scholarship_id)
        draft = self.load(scholarship_id)
        draft["reject_reason"] = reason
        self.set_status(scholarship_id, draft, "rejected")

    def withdraw(self, scholarship_id: str) -> bool:
        """Stop showing a scholarship to students. The draft stays, so it can be corrected and approved again."""
        draft, approved = self.load(scholarship_id), self.approved()
        kept = [item for item in approved if item["id"] != scholarship_id]
        if len(kept) != len(approved):
            self.write(self.approved_path, kept)
        self.set_status(scholarship_id, draft, "withdrawn")
        return len(kept) != len(approved)


def describe_rule(rule: dict) -> str:
    """Say what Python will check, so that a wrong rule is easy to notice."""
    if rule["operator"] == "manual":
        return "Người xác nhận"
    name = field_text(rule["field"])
    values = " đến ".join(rule["values"]) if rule["operator"] == "between" else ", ".join(rule["values"])
    if rule["values"] in (["true"], ["false"]):
        wanted = (rule["values"] == ["true"]) == (rule["operator"] in {"equals", "in"})
        return f"{'Phải' if wanted else 'Không được'}: {name}"
    scale = f" (thang {rule['gpa_scale']:g})" if rule["gpa_scale"] else ""
    return f"{name} {OPERATORS[rule['operator']]} {values}{scale}"


def render_tree(draft: dict) -> list[str]:
    extraction, short = draft["extraction"], draft.get("short_texts", {})
    rules = {rule["id"]: rule for rule in extraction["rules"]}
    groups = {group["id"]: group for group in extraction["groups"]}

    def lines(node: str, depth: int, path: frozenset) -> list[str]:
        indent = "  " * depth + "- "
        if node in rules:
            return [f"{indent}{short.get(node) or rules[node]['description']}", f"{'  ' * depth}  → {describe_rule(rules[node])}  [{node}]"]
        if node not in groups or node in path:
            return [f"{indent}LỖI: {node} không tồn tại hoặc lặp vòng"]
        title = "Đạt tất cả" if groups[node]["operator"] == "AND" else "Chỉ cần một trong các mục"
        return [f"{indent}{title}:"] + [line for member in groups[node]["members"] for line in lines(member, depth + 1, path | {node})]

    root = groups.get(extraction["root_group"])
    if root and root["operator"] == "AND":  # The usual outermost "all of these" needs no heading.
        return [line for member in root["members"] for line in lines(member, 0, frozenset({root["id"]}))]
    return lines(extraction["root_group"], 0, frozenset())


def render_review(draft: dict, full: bool = True) -> str:
    points = review_points(draft)

    def value(name):
        return shown_value(draft, name) or "chưa có"

    deadlines = value("deadlines")
    if isinstance(deadlines, list):
        deadlines = "; ".join(item["date_text"] + (f" ({item['note']})" if item["note"] else "") for item in deadlines)
    parts = [f"# {value('name')}", "", f"{value('provider')} | {value('country')} | Hạn: {deadlines}", f"Nguồn: {draft['source']['location']}"]
    if draft.get("trust"):
        parts += ["", "## Độ tin cậy của nguồn" + (" (sinh viên gửi)" if draft.get("submitted") else ""), "", *(f"- {line}" for line in render_trust(draft["trust"]))]
    parts += ["", f"## Phải sửa trước khi duyệt ({len(points['errors'])})", ""] + ([f"- {text}" for text in points["errors"]] or ["Không có."])
    parts += ["", f"## Nên đọc lại ({len(points['warnings'])})", ""] + ([f"- {text}" for text in points["warnings"]] or ["Không có."])
    parts += ["", "## Điều kiện", "", *render_tree(draft)]
    if full:
        translated = draft.get("quote_translations", {})
        others = [rule for rule in draft["extraction"]["rules"] if rule["condition_type"] != "mandatory"]
        if others:
            parts += ["", "## Thông tin khác (không dùng để loại)", "", *(f"- {rule['condition_type']}: {rule['description']}" for rule in others)]
        parts += ["", "## Luật và đoạn nguồn", "", "| Luật | Python kiểm tra | Nguồn ghi |", "|---|---|---|"]
        parts += [f"| {rule['id']} | {describe_rule(rule)} | {rule['evidence_quote'].replace('|', '/')}{' (Dịch: ' + translated[rule['id']].replace('|', '/') + ')' if rule['id'] in translated else ''} |" for rule in draft["extraction"]["rules"]]
        parts += ["", "## Văn bản đã chọn từ nguồn", "", draft["document"], "Toàn bộ dòng của nguồn nằm trong `source.txt`; kiểm tra xem có điều kiện nào chưa được chọn không."]
    return "\n".join(parts) + "\n"


def tree_view(draft: dict) -> dict:
    """The AND/OR tree as data, for the admin page. Same content as render_tree."""
    extraction, short, translated = draft["extraction"], draft.get("short_texts", {}), draft.get("quote_translations", {})
    rules = {rule["id"]: rule for rule in extraction["rules"]}
    groups = {group["id"]: group for group in extraction["groups"]}

    def node(key: str, path: frozenset) -> dict:
        if key in rules:
            rule = rules[key]
            return {"kind": "rule", "id": key, "text": short.get(key) or rule["description"], "check": describe_rule(rule), "field": rule["field"],
                    "operator": rule["operator"], "values": rule["values"], "quote": rule["evidence_quote"], "translation": translated.get(key)}
        if key not in groups or key in path:
            return {"kind": "broken", "id": key}
        group = groups[key]
        return {"kind": "group", "id": key, "operator": group["operator"], "members": [node(member, path | {key}) for member in group["members"]]}

    return node(extraction["root_group"], frozenset())


def draft_view(draft: dict, published: bool) -> dict:
    """Everything the admin page shows about one draft. The checks are the ones approve uses."""
    deadlines = shown_value(draft, "deadlines")
    if isinstance(deadlines, list):
        deadlines = "; ".join(item["date_text"] + (f" ({item['note']})" if item["note"] else "") for item in deadlines)
    trust = draft.get("trust")
    typed = draft.get("admin_fields", {})
    in_tree = {rule["id"] for rule in draft["extraction"]["rules"] if rule["condition_type"] == "mandatory"}
    return {
        "id": draft["id"], "status": draft["status"], "created_at": draft.get("created_at"), "submitted": bool(draft.get("submitted")),
        "reject_reason": draft.get("reject_reason"), "published": published, "source": draft["source"],
        "name": shown_value(draft, "name"), "provider": shown_value(draft, "provider"), "country": shown_value(draft, "country"), "deadlines": deadlines,
        "admin_fields": typed, "milestones": draft.get("milestones", []),
        "trust": {"level": trust["level"], "label": LEVELS[trust["level"]], "signals": trust["signals"]} if trust else None,
        "points": review_points(draft), "tree": tree_view(draft),
        "others": [{"id": rule["id"], "type": rule["condition_type"], "text": rule["description"], "quote": rule["evidence_quote"]}
                   for rule in draft["extraction"]["rules"] if rule["id"] not in in_tree],
        "discussion": [discussion_view(item) for item in discussion_of(draft)],
        "critic_used": bool(draft.get("conditions")), "usage": draft.get("usage", {}), "document": draft["document"],
    }


def list_view(draft: dict, published: bool) -> dict:
    points, trust = review_points(draft), draft.get("trust")
    return {"id": draft["id"], "name": shown_value(draft, "name"), "status": draft["status"], "created_at": draft.get("created_at"),
            "submitted": bool(draft.get("submitted")), "location": draft["source"]["location"], "published": published,
            "trust_level": trust["level"] if trust else None, "trust_label": LEVELS[trust["level"]] if trust else None,
            "errors": len(points["errors"]), "warnings": len(points["warnings"])}


def discussion_view(item: dict) -> dict:
    """One piece of feedback as a thread: what was raised, each Extractor reply and each Critic review, in round order."""
    view = {key: item.get(key) for key in ("id", "source", "type", "status", "detail", "suggestion", "rule_ids", "round", "stage")}
    view["evidence_quote"] = item.get("evidence_quote") or item.get("quote") or ""
    view["replies"] = [{key: reply.get(key) for key in ("round", "decision", "reason", "applied", "evidence_quote", "grounded")}
                       for reply in item.get("replies", [])]
    view["reviews"] = [{key: review.get(key) for key in ("round", "verdict", "explanation", "overruled")} for review in item.get("reviews", [])]
    return view
