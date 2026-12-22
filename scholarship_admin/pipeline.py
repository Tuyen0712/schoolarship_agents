"""Lines -> labelled document -> metadata and rules -> checks. Every result is a draft for a person to approve."""

import json
from pathlib import Path
import re
from typing import Literal

from openai import APIError, OpenAIError

from experiments.llm_retry import call_with_retry
from experiments.python_checks import eligibility_clauses, hard_issues, uncovered_clauses
from experiments.refine import Agents, overlaps, refine_extraction
from experiments.rule_extractor import Pacer, build_system_prompt, extract_rules
from experiments.rule_schema import load_catalog
from scholarship_admin.ingest import BULLET
from scholarship_extractor.llm import LLMError, parse_structured
from scholarship_extractor.schemas import DocumentModel, Scholarship
from scholarship_extractor.telemetry import RunMetrics
from scholarship_extractor.validation import validate_scholarship

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"name": "Tên", "provider": "Đơn vị", "country": "Quốc gia", "study_level": "Bậc học", "benefits": "Quyền lợi", "audience": "Đối tượng",
          "requirements": "Điều kiện", "gpa": "GPA tối thiểu", "language": "Yêu cầu ngoại ngữ", "deadline": "Hạn"}
BRANCH_WORDS = re.compile(r"\b(hoặc|trừ|ngoại lệ|riêng|nếu|or|unless|except|if)\b", re.IGNORECASE)
COMPLEX_CLAUSES = 2
# A line chosen for several labels is copied once, under the first of these.
LABEL_PRIORITY = ("gpa", "language", "deadline", "requirements", "audience", "benefits", "study_level", "country", "provider", "name")
EXCLUSION_HEADING = re.compile(r"\b(not eligible|ineligible|cannot|may not|must not|excluded?|không đủ điều kiện|không được|không nhận|loại trừ|bị loại)\b.*:$", re.IGNORECASE)
EXCEPTION_WORDS = re.compile(r"\b(unless|except|excluding|exception|however|only after|trừ|ngoại lệ|riêng)\b", re.IGNORECASE)
# Nobody is normally required to be in one of these situations; "must be true" is almost always a lost negation.
EXCLUSION_FIELDS = {"has_host_country_nationality", "dual_citizenship", "lost_host_country_citizenship", "refugee_status_granted", "transfer_student",
                    "excluded_faculty_program", "preparatory_program", "graduate_of_host_institution", "current_student_of_host_institution",
                    "enrolled_same_level_in_host_country", "enrolled_in_host_country", "lived_in_host_country", "studied_in_host_country",
                    "previous_award_of_provider", "high_income_country_year", "host_government_relation"}


class Passage(DocumentModel):
    label: Literal["name", "provider", "country", "study_level", "benefits", "audience", "requirements", "gpa", "language", "deadline"]
    first_line: int
    last_line: int


class PassageSelection(DocumentModel):
    passages: list[Passage]


def is_labelled(lines: list[str]) -> bool:
    """Text already written like dataset/*.txt needs no selection."""
    labels = {line.partition(":")[0].strip() for line in lines}
    return "Tên" in labels and "Điều kiện" in labels


def exclusion_heading(lines: list[str], number: int) -> str:
    """The heading of the list this bullet belongs to, when that heading turns its items into exclusions."""
    if not lines[number - 1].startswith(BULLET):
        return ""
    above = number - 1
    while above and lines[above - 1].startswith(BULLET):
        above -= 1
    heading = lines[above - 1] if above else ""
    return heading if EXCLUSION_HEADING.search(heading) else ""


def build_document(lines: list[str], passages: list[dict], url: str | None) -> tuple[str, list[int]]:
    """Copy the chosen lines word for word. Return the document and the used line numbers."""
    chosen = {}
    for item in passages:
        first, last = max(1, item["first_line"]), min(len(lines), item["last_line"])
        chosen.setdefault(item["label"], set()).update(range(first, last + 1))
    taken = set()
    for label in LABEL_PRIORITY:
        if label in chosen:
            chosen[label] -= taken
            taken |= chosen[label]
    parts = []

    def sentence(number):
        line = lines[number - 1]
        heading = exclusion_heading(lines, number)
        text = line.removeprefix(BULLET)
        # Without its heading, "Hold refugee status" reads like a requirement instead of an exclusion.
        text = f"{heading} {text}" if heading else text
        # End each line so that bullet points without punctuation stay separate conditions.
        return text if re.search(r"[.;:!?]$", text) else text + ";"

    for label, title in LABELS.items():
        numbers = sorted(chosen.get(label, ()))
        if numbers:
            text = " ".join(sentence(number) for number in numbers if not is_repeated_heading(lines, number))
            parts.append(f"{title}: {text}")
    if url:
        parts.append(f"Nguồn: {url}")
    return "\n".join(parts) + "\n", sorted(taken)


def is_repeated_heading(lines: list[str], number: int) -> bool:
    """An exclusion heading is copied into each of its items, so the heading line itself is not needed."""
    return bool(EXCLUSION_HEADING.search(lines[number - 1])) and number < len(lines) and lines[number].startswith(BULLET)


def is_complex(document: str) -> bool:
    return sum(bool(BRANCH_WORDS.search(text)) for _, _, text in eligibility_clauses(document)) >= COMPLEX_CLAUSES


class ShortText(DocumentModel):
    rule_id: str
    text: str
    translation: str | None


class ShortTexts(DocumentModel):
    items: list[ShortText]


class LoggedAgents(Agents):
    """The same agents, saying which step they are on, so a long run can be followed from the website."""
    log = print
    _counts: dict

    def _step(self, key: str, text: str) -> None:
        counts = self.__dict__.setdefault("_counts", {})
        counts[key] = counts.get(key, 0) + 1
        self.log(f"  {text} · lần {counts[key]}...")

    def read_conditions(self, *args, **kwargs):
        self._step("read", "A2 đọc các điều kiện trong tài liệu")
        return super().read_conditions(*args, **kwargs)

    def critique(self, *args, **kwargs):
        self._step("critique", "A2 phản biện bộ luật")
        return super().critique(*args, **kwargs)

    def revise(self, *args, **kwargs):
        self._step("revise", "A1 sửa theo góp ý")
        return super().revise(*args, **kwargs)


class Pipeline:
    def __init__(self, *, client, settings, delay: float = 1.0, max_retries: int = 5, retry_wait: float = 20.0, log=print):
        self.client, self.settings, self.log = client, settings, log
        self.pacer, self.max_retries, self.retry_wait = Pacer(delay), max_retries, retry_wait

    def ask(self, prompt: str, text: str, schema, metrics) -> dict:
        self.pacer.wait()
        messages = [{"role": "system", "content": prompt}, {"role": "user", "content": text}]
        return call_with_retry(
            lambda: parse_structured(client=self.client, provider=self.settings.provider, model=self.settings.model, messages=messages,
                                     schema=schema, max_output_tokens=12000, metrics=metrics),
            max_retries=self.max_retries, base_wait=self.retry_wait).model_dump(mode="json")

    def select(self, lines: list[str], url: str | None, focus: str, metrics) -> tuple[str, list[int]]:
        if is_labelled(lines):
            document = "\n".join(line.removeprefix(BULLET) for line in lines) + "\n"
            return (document if "Nguồn:" in document or not url else document + f"Nguồn: {url}\n"), list(range(1, len(lines) + 1))
        numbered = "\n".join(f"{number}: {line}" for number, line in enumerate(lines, 1))
        prompt = (ROOT / "prompts/select_passages.md").read_text(encoding="utf-8")
        passages = self.ask(prompt, f"focus: {focus}\n\nCÁC DÒNG\n{numbered}", PassageSelection, metrics)["passages"]
        if not any(item["label"] in {"audience", "requirements", "gpa", "language"} for item in passages):
            raise LLMError("Không tìm thấy dòng nào nêu điều kiện trong tài liệu này. Kiểm tra lại link, hoặc chép phần điều kiện vào file .txt")
        return build_document(lines, passages, url)

    def metadata(self, document: str, metrics) -> tuple[dict | None, dict]:
        """Name, country, deadlines... A failure here does not lose the rules; the admin can fill it in."""
        prompt = (ROOT / "prompts/extract_scholarship.md").read_text(encoding="utf-8-sig")
        try:
            record = self.ask(prompt, document, Scholarship, metrics)
        except APIError:
            raise
        except (ValueError, OpenAIError) as exc:
            return None, {"requires_review": True, "error": str(exc) if isinstance(exc, LLMError) else type(exc).__name__}
        report = validate_scholarship(record, document)
        return record, {"requires_review": report["requires_review"], "fields": [item for item in report["fields"] if item["requires_review"]]}

    def rules(self, document: str, use_critic: bool, folder: Path, metrics) -> dict:
        catalog = load_catalog()
        self.pacer.wait()
        extraction = call_with_retry(
            lambda: extract_rules(document, client=self.client, provider=self.settings.provider, model=self.settings.model,
                                  system_prompt=build_system_prompt(), metrics=metrics),
            max_retries=self.max_retries, base_wait=self.retry_wait).model_dump(mode="json")
        result = {"discussion": []}
        for mode in ("python", "critic") if use_critic else ("python",):
            agents = LoggedAgents(mode=mode, run_number=1, client=self.client, settings=self.settings, pacer=self.pacer, max_retries=self.max_retries,
                                  retry_wait=self.retry_wait, cache_dir=folder / "conditions")
            agents.log = self.log
            self.log(f"  {'Critic đối chiếu với nguồn' if mode == 'critic' else 'Python kiểm tra luật'}...")
            step = refine_extraction(document, extraction, mode=mode, agents=agents, catalog=catalog, max_rounds=2, metrics=metrics)
            extraction = step["extraction"]
            result = {"outcome": step["outcome"], "conditions": step.get("conditions", []), "discussion": [*result["discussion"], *({**item, "stage": mode, "id": STAGE_MARK[mode] + item["id"].lstrip("F")} for item in step["discussion"])]}
        return {"extraction": extraction, **result}

    def short_texts(self, extraction: dict, metrics) -> tuple[dict[str, str], dict[str, str]]:
        """A short Vietnamese sentence per rule, and a translation of each foreign quote. For people to read; they never change a rule."""
        prompt = (ROOT / "prompts/short_rule_texts.md").read_text(encoding="utf-8")
        rules = [{"rule_id": rule["id"], "source": rule["evidence_quote"], "topic": rule["description"]} for rule in extraction["rules"]]
        try:
            items = self.ask(prompt, json.dumps(rules, ensure_ascii=False), ShortTexts, metrics)["items"]
        except APIError:
            raise
        except (ValueError, OpenAIError):
            return {}, {}  # The original descriptions are shown instead.
        known = {rule["id"] for rule in extraction["rules"]}
        items = [item for item in items if item["rule_id"] in known]
        return ({item["rule_id"]: item["text"].strip() for item in items if item["text"].strip()},
                {item["rule_id"]: item["translation"].strip() for item in items if (item["translation"] or "").strip()})

    def run(self, lines: list[str], *, url: str | None, focus: str, critic: str, folder: Path) -> dict:
        metrics = RunMetrics()
        self.log("  Chọn phần liên quan...")
        document, used = self.select(lines, url, focus, metrics)
        self.log("  Trích thông tin học bổng và điều kiện...")
        scholarship, checks = self.metadata(document, metrics)
        use_critic = critic == "always" or critic == "auto" and is_complex(document)
        rules = self.rules(document, use_critic, folder, metrics)
        self.log("  Viết tóm tắt tiếng Việt...")
        rules["short_texts"], rules["quote_translations"] = self.short_texts(rules["extraction"], metrics)
        snapshot = metrics.snapshot("succeeded")
        return {"document": document, "used_lines": used, "scholarship": scholarship, "scholarship_checks": checks, "critic_used": use_critic, **rules,
                "usage": {"llm_calls": snapshot["llm_calls"], "total_tokens": snapshot["token_totals"]["total_tokens"]}}


def shown_value(draft: dict, key: str):
    """A value typed by the admin wins over the extracted one."""
    typed = draft.get("admin_fields", {}).get(key)
    if typed:
        return typed
    value = ((draft["scholarship"] or {}).get(key) or {}).get("value")
    if key == "name" and isinstance(value, str):
        # A heading copied from a call for applications: "1. The Stipendium Hungaricum Scholarship Programme ..... 4".
        value = re.sub(r"\s*\.{3,}\s*\d*\s*$", "", re.sub(r"^\s*\d{1,2}(\.\d{1,2})*\.?\s+", "", value)).strip() or None
    if key == "provider" and isinstance(value, str) and len(value) > 150:
        return None  # A paragraph about the programme, not the name of who gives it; the admin types it.
    return value


STAGE_MARK = {"python": "P", "critic": "C", "self": "S"}


def discussion_of(draft: dict) -> list[dict]:
    """The feedback of every stage. Each stage numbers its own from F1, so the stage is put in the id: P3, C3."""
    items = draft.get("discussion", [])
    if len({item["id"] for item in items}) == len(items):
        return items
    return [{**item, "id": STAGE_MARK.get(item.get("stage"), "") + item["id"].lstrip("F")} if item.get("stage") in STAGE_MARK else item for item in items]


def in_or_group(extraction: dict) -> set[str]:
    """Rules that have an alternative somewhere above them in the tree."""
    groups, found = {group["id"]: group for group in extraction["groups"]}, set()

    def walk(node, inside, path):
        if node in path:
            return
        if node in groups:
            for member in groups[node]["members"]:
                walk(member, inside or groups[node]["operator"] == "OR" and len(groups[node]["members"]) > 1, path | {node})
        elif inside:
            found.add(node)

    walk(extraction["root_group"], False, frozenset())
    return found


def suspicious_rules(extraction: dict, document: str) -> tuple[list[str], list[str]]:
    """Rules that are formally valid but would probably judge students wrongly."""
    errors, warnings, lost = [], [], []
    alternatives = in_or_group(extraction)
    clauses = [text for _, _, text in eligibility_clauses(document)]
    nationality_quotes = {rule["evidence_quote"] for rule in extraction["rules"] if rule["field"] == "has_host_country_nationality"}
    for rule in extraction["rules"]:
        if rule["condition_type"] != "mandatory" or rule["operator"] == "manual":
            continue
        required = rule["values"] == ["true"] and rule["operator"] in {"equals", "in"} or rule["values"] == ["false"] and rule["operator"] in {"not_equals", "not_in"}
        if rule["field"] in EXCLUSION_FIELDS and required and rule["id"] not in alternatives:
            errors.append(f"{rule['id']}: đang BẮT BUỘC sinh viên phải thuộc diện \"{field_text(rule['field'])}\". Có thể bị đọc ngược ý phủ định")
            continue
        if rule["field"] == "dual_citizenship" and rule["evidence_quote"] in nationality_quotes:
            warnings.append(f"{rule['id']}: loại mọi người có hai quốc tịch, trong khi nguồn có thể chỉ nói về quốc tịch nước cấp học bổng")
            continue
        source = next((text for text in clauses if rule["evidence_quote"] in text), rule["evidence_quote"])
        if rule["id"] not in alternatives and EXCEPTION_WORDS.search(source):
            lost.append(rule["id"])
    if lost:
        warnings.append("Nguồn có ngoại lệ mà luật không có, sinh viên thuộc ngoại lệ sẽ bị loại oan: " + ", ".join(lost))
    return errors, warnings


def shorten(text: str, limit: int = 110) -> str:
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "..."


def field_text(name: str) -> str:
    entry = load_catalog().get(name)
    return entry["description"].partition(".")[0] if entry else name


def review_points(draft: dict) -> dict[str, list[str]]:
    """What the admin must look at. Computed from the current draft, so manual edits are checked again."""
    document, extraction, catalog = draft["document"], draft["extraction"], load_catalog()
    errors = [f"{item['type']} ({item['rule_id'] or 'cây điều kiện'}): {item['detail']}" for item in hard_issues(extraction, document, catalog)]
    if not any(rule["condition_type"] == "mandatory" for rule in extraction["rules"]):
        errors.append("Chưa có điều kiện bắt buộc nào")
    if not shown_value(draft, "name"):
        errors.append("Chưa có tên học bổng")
    found, warnings = suspicious_rules(extraction, document)
    errors += found
    discussion = discussion_of(draft)
    warnings += [f"Hai agent còn bất đồng ({item['id']}): {shorten(item['detail'])}" for item in discussion if item["status"] == "needs_human"]
    warnings += [f"Đã sửa nhưng chưa được kiểm lại ({item['id']}): {shorten(item['detail'])}" for item in discussion if item["status"] == "accepted_unverified"]
    warnings += [f"Critic đã rút góp ý này, nên đọc lại ({item['id']}): {shorten(item['detail'])}" for item in discussion if item["status"] == "withdrawn"]
    # A clause the two agents still argue about is already listed above; say it once.
    argued = [item.get("evidence_quote") or "" for item in discussion if item["status"] in {"needs_human", "accepted_unverified"} and item.get("source") != "python"]
    clauses = eligibility_clauses(document)
    stated = {item["clause_number"] for item in draft.get("conditions") or []}
    unread = []
    for item in uncovered_clauses(extraction, document):
        number = next(index for index, clause in enumerate(clauses, 1) if clause[0] == item["start"])
        if (not stated or number in stated) and not any(overlaps(quote, item["text"]) for quote in argued):
            unread.append(shorten(item["text"]))  # Without "stated": the Critic read the other clauses and found only background.
    warnings += [f"Câu chưa có luật: {text}" for text in unread]
    typed = draft.get("admin_fields", {})
    missing = [title for key, title in (("provider", "đơn vị"), ("country", "quốc gia"), ("deadlines", "hạn nộp")) if not shown_value(draft, key)]
    missing += [title for key, title in (("funding", "loại tài trợ"),) if not typed.get(key)]
    if not typed.get("level") and not any(rule["field"] == "target_degree" and rule["condition_type"] == "mandatory" for rule in extraction["rules"]):
        missing.append("bậc học")
    if missing:
        warnings.append("Còn thiếu " + ", ".join(missing) + ". Website cần các mục này, nhập bằng lệnh set")
    if draft["scholarship_checks"].get("error"):
        warnings.append(f"Không trích được thông tin chung: {draft['scholarship_checks']['error']}")
    return {"errors": errors, "warnings": warnings}
