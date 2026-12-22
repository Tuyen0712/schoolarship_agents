"""Configurations B and C: improve an existing extraction with feedback.

B (python_feedback) starts from a single_agent folder. Python checks report definite defects and
unquoted clauses, and the Extractor revises its own answer.
C (critic) starts from a python_feedback folder. The Critic Agent first lists the conditions of the
document without seeing any rule, then compares the rules with that list. The Extractor answers every
piece of feedback and revises, and the Critic reviews those answers.

S (self_review) is the control for C. It also starts from a python_feedback folder and makes the same
calls with the same instructions, Python checks and coordinator. The only difference: there is no
separate Critic. The Extractor reviews its own rules in the conversation where it wrote them, so it
cannot read the document without already knowing its answer. C against S shows whether the gain of C
comes from a second, independent agent or only from more LLM calls.

Each configuration reuses the earlier answers, so A, B, S and C are compared on the same extractions.
This module must never read data/rules, field_map.json or the student profiles.
"""

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys

from dotenv import load_dotenv
from openai import APIError, OpenAIError

from experiments.llm_retry import call_with_retry, is_infrastructure_failure
from experiments.python_checks import eligibility_clauses, hard_issues, uncovered_clauses
from experiments.rule_extractor import (
    MANIFEST, ROOT, Pacer, build_system_prompt, read_json, record_document, run_all, run_once, save_json, select_sources, source_folder,
)
from experiments.rule_schema import (
    HERE, ConditionInventory, CriticReport, Revision, RevisionForCritic, catalog_text, load_catalog, text_hash,
)
from scholarship_extractor.llm import LLMError, parse_structured, resolve_settings

# mode: (configuration name, configuration it continues from)
CONDITION_CACHE = HERE / "cache" / "conditions"
SELF_CONDITION_CACHE = HERE / "cache" / "conditions_self"
MISSING_KINDS = {"missing_condition", "condition_without_rule"}
MODES = {"python": ("python_feedback", "single_agent"), "critic": ("critic", "python_feedback"), "self": ("self_review", "python_feedback")}
REVIEW_MODES = {"critic", "self"}  # Modes with a review step: by a separate Critic, or by the Extractor itself.
# The review prompts of each mode: (reading, review, extra part of the revision prompt).
REVIEW_PROMPTS = {"critic": ("read_conditions.md", "critique_rules.md", "revise_with_critic.md"),
                  "self": ("self_read_conditions.md", "self_critique_rules.md", "revise_self_review.md")}


def read_prompt(name: str) -> str:
    return (HERE / "prompts" / name).read_text(encoding="utf-8")


def build_revise_prompt(mode: str = "python") -> str:
    return build_system_prompt() + read_prompt("revise_rules.md") + (read_prompt(REVIEW_PROMPTS[mode][2]) if mode in REVIEW_MODES else "")


def build_critic_prompt(mode: str = "critic") -> str:
    return read_prompt(REVIEW_PROMPTS[mode][1]).rstrip() + "\n" + catalog_text(load_catalog()) + "\n"


def mode_prompts(mode: str) -> str:
    """Every prompt a mode uses; its hash prevents mixing two versions in one folder."""
    return build_revise_prompt(mode) + (read_prompt(REVIEW_PROMPTS[mode][0]) + build_critic_prompt(mode) if mode in REVIEW_MODES else "")


class Agents:
    """The LLM roles. Every request is paced and retried on 429/503.

    In critic mode the reading and the review are done by a separate agent: a new conversation whose
    system prompt is the Critic's. In self mode they are done by the Extractor, in the conversation
    where it wrote the rules: its own system prompt, the document, its own answer, then the task.
    The revision is the same request in both modes.
    """

    def __init__(self, *, mode: str, run_number: int, client, settings, pacer, max_retries: int, retry_wait: float, cache_dir: Path | None = None):
        self.mode, self.run_number = mode, run_number
        self.cache_dir = cache_dir or (SELF_CONDITION_CACHE if mode == "self" else CONDITION_CACHE)
        self.client, self.settings, self.pacer = client, settings, pacer
        self.max_retries, self.retry_wait = max_retries, retry_wait
        review = mode if mode in REVIEW_MODES else "critic"
        self.revise_prompt, self.critic_prompt = build_revise_prompt(mode), build_critic_prompt(review)
        self.reader_prompt = read_prompt(REVIEW_PROMPTS[review][0])

    def review_messages(self, task_prompt: str, payload: dict, document: str, extraction: dict) -> list[dict]:
        """Messages of one review step. Only self mode puts the Extractor's own conversation first."""
        if self.mode != "self":
            return [{"role": "system", "content": task_prompt}, {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]
        return [{"role": "system", "content": build_system_prompt()},
                {"role": "user", "content": json.dumps({"document": document}, ensure_ascii=False)},
                {"role": "assistant", "content": json.dumps(extraction, ensure_ascii=False)},
                {"role": "user", "content": task_prompt.rstrip() + "\n\nDỮ LIỆU:\n" + json.dumps(payload, ensure_ascii=False)}]

    def ask(self, system_prompt: str, payload: dict, schema, metrics, *, messages: list[dict] | None = None):
        messages = messages or [{"role": "system", "content": system_prompt},
                                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]
        self.pacer.wait()
        return call_with_retry(
            lambda: parse_structured(client=self.client, provider=self.settings.provider, model=self.settings.model,
                                     messages=messages, schema=schema, max_output_tokens=12000, metrics=metrics),
            max_retries=self.max_retries, base_wait=self.retry_wait).model_dump(mode="json")

    def read_conditions(self, document: str, metrics, extraction: dict | None = None) -> tuple[list[dict], dict]:
        """List the conditions. The Critic sees no rule, so a wrong rule cannot steer its reading.

        In self mode the Extractor reads again after its own answer, which is the point of that control.
        The list is saved and reused when a later stage is run again. Each repetition has its own list.
        The saved request times and tokens still count as cost.
        """
        parts = [self.settings.provider, self.settings.model, self.reader_prompt, document]
        if self.mode == "self":  # Its reading also depends on its own answer. Critic keys stay as before.
            parts.append(json.dumps(extraction, ensure_ascii=False, sort_keys=True))
        key = text_hash("\n".join(parts))[:12]
        saved_path = self.cache_dir / f"run_{self.run_number:02d}_{key}.json"
        if saved_path.exists():
            saved = read_json(saved_path)
            metrics.calls.extend(saved["api_calls"])
            return saved["conditions"], saved["notes"]
        first_call = len(metrics.calls)
        texts = clause_texts(document)
        clauses = [{"number": number, "text": text} for number, text in enumerate(texts, 1)]
        payload = {"document": document, "clauses": clauses}
        readings = usable_readings(self.ask(self.reader_prompt, payload, ConditionInventory, metrics,
                                            messages=self.review_messages(self.reader_prompt, payload, document, extraction)), range(1, len(texts) + 1))
        skipped = [number for number in range(1, len(texts) + 1) if number not in readings]
        unsplit = [number for number, reading in readings.items() if looks_unsplit(texts[number - 1], reading)]
        again = sorted({*skipped, *unsplit})
        if again:
            payload = {"document": document, "clauses": [clauses[number - 1] for number in again],
                       "note": "Lần đọc trước bỏ qua các câu này hoặc chưa tách các vế của 'hoặc'. Đọc lại từng câu; nếu thật sự chỉ có một điều kiện thì giữ một mục."}
            readings.update(usable_readings(self.ask(self.reader_prompt, payload, ConditionInventory, metrics,
                                                     messages=self.review_messages(self.reader_prompt, payload, document, extraction)), again))
        conditions = number_conditions(readings)
        notes = {"skipped_clauses": skipped, "unsplit_clauses": unsplit, "never_read": [number for number in skipped if number not in readings]}
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        save_json(saved_path, {"document_title": document.partition("\n")[0].strip(), "run": self.run_number, "model": self.settings.model,
                               "conditions": conditions, "notes": notes,
                               "api_calls": [dict(call) for call in metrics.calls[first_call:] if call["status"] == "succeeded"]})
        return conditions, notes

    def critique(self, document: str, extraction: dict, conditions: list[dict], discussion: list[dict], unrequested: list[str], metrics) -> dict:
        # Descriptions often repeat the whole source sentence, which hides that a rule covers only half of it.
        rules = [{key: value for key, value in rule.items() if key != "description"} for rule in extraction["rules"]]
        payload = {"document": document, "conditions": conditions, "extraction": {**extraction, "rules": rules},
                   "discussion": discussion, "unrequested_changes": unrequested}
        report = self.ask(self.critic_prompt, payload, CriticReport, metrics,
                          messages=self.review_messages(self.critic_prompt, payload, document, extraction))
        report["unchecked_first"] = unchecked_conditions(report, conditions)
        if report["unchecked_first"]:
            rest = [item for item in conditions if item["id"] in report["unchecked_first"]]
            again = {**payload, "conditions": rest, "discussion": []}
            second = self.ask(self.critic_prompt, again, CriticReport, metrics,
                              messages=self.review_messages(self.critic_prompt, again, document, extraction))
            report["condition_checks"] += second["condition_checks"]
            report["issues"] += second["issues"]
        return report

    def revise(self, document: str, extraction: dict, feedback: list[dict], metrics) -> dict:
        payload = {"document": document, "previous_extraction": extraction, "feedback": feedback}
        return self.ask(self.revise_prompt, payload, RevisionForCritic if self.mode in REVIEW_MODES else Revision, metrics)


def usable_readings(answer: dict, numbers) -> dict[int, dict]:
    return {item["clause_number"]: item for item in answer["clauses"] if item["clause_number"] in numbers}


def looks_unsplit(text: str, reading: dict) -> bool:
    return reading["kind"] == "requirement" and len(reading["conditions"]) < 2 and " hoặc " in f" {text.casefold()} ".replace("hoặc tương đương", "")


def number_conditions(readings: dict[int, dict]) -> list[dict]:
    """Give every condition an id. Background clauses are left out, so they cause no false alarms."""
    found = [{"clause_number": number, "kind": reading["kind"], "condition": item["condition"].strip(), "applies_when": item["applies_when"].strip()}
             for number, reading in sorted(readings.items()) if reading["kind"] != "information"
             for item in reading["conditions"] if item["condition"].strip()]
    return [{"id": f"C{number}", **item} for number, item in enumerate(found, 1)]


def unchecked_conditions(report: dict, conditions: list[dict]) -> list[str]:
    checked = {check["condition_id"] for check in report["condition_checks"]}
    return [item["id"] for item in conditions if item["id"] not in checked]


def overlaps(first: str, second: str) -> bool:
    return bool(first.strip() and second.strip()) and (first in second or second in first)


def clause_texts(document: str) -> list[str]:
    return [text for _, _, text in eligibility_clauses(document)]


class Discussion:
    """Short-term memory of one document: every piece of feedback with the replies and reviews it received.

    Nothing is carried over to another document, so repetitions and documents stay independent.
    """

    def __init__(self):
        self.items: list[dict] = []

    def add(self, number: int, source: str, kind: str, rule_ids: list[str], detail: str, evidence_quote: str = "", suggestion: str = "") -> dict:
        item = {"id": f"F{len(self.items) + 1}", "round": number, "source": source, "type": kind, "rule_ids": rule_ids,
                "evidence_quote": evidence_quote, "detail": detail, "suggestion": suggestion, "status": "open", "replies": [], "reviews": []}
        self.items.append(item)
        return item

    def open_items(self, from_critic: bool) -> list[dict]:
        """Python re-checks its own defects; the Critic reviews everything that needed reading the text."""
        return [item for item in self.items if item["status"] == "open" and (item["source"] != "python") == from_critic]

    def for_critic(self) -> list[dict]:
        return [item for item in self.items if item["source"] != "python"]

    def record_replies(self, sent: list[dict], replies: list[dict], number: int, *, document: str, applied: bool, changed: bool) -> None:
        by_id = {reply["feedback_id"]: reply for reply in replies}
        for item in sent:
            reply = by_id.get(item["id"]) or {"decision": "no_reply", "reason": ""}
            entry = {"round": number, "decision": reply["decision"], "reason": reply["reason"], "applied": applied and changed}
            if "evidence_quote" in reply:
                entry.update(evidence_quote=reply["evidence_quote"], grounded=bool(reply["evidence_quote"].strip()) and reply["evidence_quote"] in document)
            item["replies"].append(entry)
            if item["type"] == "uncovered_clause":
                item["status"] = "answered"  # Only a reminder; Python cannot judge the answer.

    def finish(self) -> None:
        """Whatever is still open is either accepted without a later check, or a disagreement for a person."""
        for item in self.items:
            if item["status"] == "open":
                last = item["replies"][-1] if item["replies"] else None
                disputed = item["reviews"] and item["reviews"][-1]["verdict"] == "still_open" and (
                    not last or item["reviews"][-1]["round"] > last["round"])
                accepted = last is not None and last["decision"] == "accepted" and last["applied"]
                item["status"] = "accepted_unverified" if accepted and not disputed else "needs_human"


def python_feedback(discussion: Discussion, number: int, extraction: dict, document: str, defects: list[dict], mentioned: set[str]) -> list[dict]:
    """Close repaired defects, then return the ones still present, new ones and clauses not mentioned before."""
    def key(kind, rule_ids, detail):
        return kind, tuple(rule_ids), detail

    current = {key(item["type"], [item["rule_id"]] if item["rule_id"] else [], item["detail"]): item for item in defects}
    send = []
    for item in discussion.open_items(from_critic=False):
        if current.pop(key(item["type"], item["rule_ids"], item["detail"]), None) is None:
            item["status"] = "resolved"
        else:
            send.append(item)
    send += [discussion.add(number, "python", kind, list(rule_ids), detail) for kind, rule_ids, detail in current]
    for clause in uncovered_clauses(extraction, document):
        if clause["text"] not in mentioned:  # Many are background text, so each one is mentioned once.
            mentioned.add(clause["text"])
            send.append(discussion.add(number, "python", "uncovered_clause", [], clause["text"]))
    return send


def holds_one_condition(rule: dict, catalog: dict) -> bool:
    """Lists and ranges can express several conditions of one clause; a yes/no value or one threshold cannot."""
    if rule["condition_type"] != "mandatory" or rule["operator"] == "between":
        return False
    return rule["field"] == "other" or catalog.get(rule["field"], {}).get("type") in {"boolean", "number"}


def represented_by(report: dict, extraction: dict) -> dict[str, list[str]]:
    """Condition id -> existing rules the Critic named for it."""
    known = {rule["id"] for rule in extraction["rules"]}
    table = {}
    for check in report["condition_checks"]:
        table.setdefault(check["condition_id"], []).extend(rule_id for rule_id in check["rule_ids"] if rule_id in known)
    return table


def audit_condition_checks(report: dict, extraction: dict, document: str, catalog: dict, conditions: list[dict]) -> list[dict]:
    """Find contradictions in the Critic's own table that it did not report as issues. Only requirements are audited."""
    clauses = clause_texts(document)
    rules = {rule["id"]: rule for rule in extraction["rules"]}
    table = represented_by(report, extraction)
    problems = {check["condition_id"]: check["problem"].strip() for check in report["condition_checks"] if not check["correct"]}
    missing, shared, wrong = {}, {}, []
    for item in conditions:
        if item["kind"] != "requirement" or item["id"] not in table:
            continue
        number, rule_ids = item["clause_number"], list(dict.fromkeys(table[item["id"]]))
        text = item["condition"] + (f" (áp dụng khi: {item['applies_when']})" if item["applies_when"] else "")
        if not rule_ids:
            missing.setdefault(number, []).append(text)
            continue
        if len(rule_ids) == 1 and holds_one_condition(rules[rule_ids[0]], catalog):
            shared.setdefault((number, rule_ids[0]), []).append(text)
        if problems.get(item["id"]):
            wrong.append((number, rule_ids, f"{text}: {problems[item['id']]}"))
    found = [{"kind": "condition_without_rule", "rule_ids": [], "evidence_quote": clauses[number - 1],
              "detail": "Chưa có luật nào cho: " + "; ".join(texts)} for number, texts in missing.items()]
    found += [{"kind": "one_rule_for_several_conditions", "rule_ids": [rule_id], "evidence_quote": clauses[number - 1],
               "detail": f"Một luật đang được dùng cho {len(texts)} điều kiện: " + "; ".join(texts)}
              for (number, rule_id), texts in shared.items() if len(texts) > 1]
    found += [{"kind": "rule_does_not_match_condition", "rule_ids": rule_ids, "evidence_quote": clauses[number - 1], "detail": detail}
              for number, rule_ids, detail in wrong]
    return [item for item in found if not any(overlaps(issue["evidence_quote"], item["evidence_quote"]) for issue in report["issues"])]


def split_critic_issues(report: dict, extraction: dict, document: str) -> tuple[list[dict], list[dict]]:
    """Keep only issues the document can back up. The Critic may be wrong, so its quotes are checked too."""
    known = {rule["id"] for rule in extraction["rules"]}
    kept, dropped = [], []
    for issue in report["issues"]:
        quote = issue["evidence_quote"]
        needs_rule = issue["issue_type"] not in {"missing_condition", "wrong_logic"}
        rule_ids = [rule_id for rule_id in issue["rule_ids"] if rule_id in known]
        if not quote.strip() or quote not in document or needs_rule and not rule_ids:
            dropped.append(issue)
        else:
            kept.append({"kind": issue["issue_type"], "rule_ids": rule_ids, "evidence_quote": quote,
                         "detail": issue["explanation"], "suggestion": issue["suggestion"]})
    return kept, dropped


def objection(item: dict, verdict: str, report: dict, extraction: dict, document: str, conditions: list[dict]) -> str:
    """Why the Critic may not close this item yet. It stops one agent from simply trusting the other's reasoning."""
    reply = item["replies"][-1]
    if verdict == "resolved" and reply["decision"] == "accepted" and not reply["applied"]:
        return "Extractor nói đã sửa nhưng bộ luật không thay đổi."
    if verdict != "withdrawn":
        return ""
    if reply["decision"] == "rejected" and not reply.get("grounded", True):
        return "Lý do từ chối không kèm trích dẫn có thật trong tài liệu."
    if item["type"] in MISSING_KINDS:
        table, clauses = represented_by(report, extraction), clause_texts(document)
        special = [condition for condition in conditions if condition["kind"] == "requirement" and condition["applies_when"]
                   and not table.get(condition["id"]) and overlaps(item["evidence_quote"], clauses[condition["clause_number"] - 1])]
        if special:
            return ("Điều kiện chỉ áp dụng cho một trường hợp vẫn cần luật, đặt chung nhóm AND với luật xác định trường hợp đó và nối với trường hợp khác bằng OR: "
                    + "; ".join(f"{condition['condition']} (áp dụng khi: {condition['applies_when']})" for condition in special))
    return ""


def critic_feedback(discussion: Discussion, number: int, report: dict, extraction: dict, document: str, catalog: dict,
                    conditions: list[dict], source: str = "critic") -> tuple[list[dict], list[dict]]:
    """Apply the Critic's reviews of earlier feedback, then add its new issues. Return (to send, dropped)."""
    send = []
    open_items = {item["id"]: item for item in discussion.open_items(from_critic=True)}
    for review in report["reviews"]:
        item = open_items.pop(review["feedback_id"], None)
        if item is None:
            continue
        verdict = review["verdict"]
        if verdict == "resolved" and item["replies"][-1]["decision"] == "rejected":
            verdict = "withdrawn"  # Nothing was changed for it, so agreeing now means taking it back.
        entry = {"round": number, "verdict": verdict, "explanation": review["explanation"]}
        reason = objection(item, verdict, report, extraction, document, conditions)
        if reason:
            entry.update(verdict="still_open", explanation=reason, overruled=verdict)
            verdict = "still_open"
        item["reviews"].append(entry)
        if verdict == "still_open":
            send.append(item)
        else:
            item["status"] = verdict
    kept, dropped = split_critic_issues(report, extraction, document)
    earlier = list(discussion.for_critic())

    def add(source, issue):
        send.append(discussion.add(number, source, issue["kind"], issue["rule_ids"], issue["detail"],
                                   issue["evidence_quote"], issue.get("suggestion", "")))

    for issue in kept:
        if any((item["type"], item["evidence_quote"]) == (issue["kind"], issue["evidence_quote"]) for item in earlier):
            dropped.append(issue)  # Already discussed; its review above decides what happens.
        else:
            add(source, issue)
    for issue in audit_condition_checks(report, extraction, document, catalog, conditions):
        related = [item for item in earlier if overlaps(item["evidence_quote"], issue["evidence_quote"])]
        if not related:
            add("audit", issue)
        elif related[-1]["status"] == "resolved":
            # The Critic calls it resolved, but its own table still shows the gap.
            related[-1]["status"] = "open"
            related[-1]["reviews"].append({"round": number, "verdict": "still_open", "explanation": issue["detail"], "overruled": "resolved"})
            send.append(related[-1])
        else:
            dropped.append(issue)
    return send, dropped


def unrequested_changes(before: dict, after: dict, sent: list[dict]) -> list[str]:
    """Rules that were added, changed or removed although no feedback named them or quoted their text."""
    def content(extraction):
        return {rule["id"]: {key: value for key, value in rule.items() if key != "description"} for rule in extraction["rules"]}

    old, new = content(before), content(after)
    named = {rule_id for item in sent for rule_id in item["rule_ids"]}
    quotes = [item["evidence_quote"] or item["detail"] for item in sent]
    return [rule_id for rule_id in sorted(old.keys() | new.keys())
            if old.get(rule_id) != new.get(rule_id) and rule_id not in named
            and not any(overlaps((new.get(rule_id) or old[rule_id])["evidence_quote"], quote) for quote in quotes)]


def revise_and_repair(document: str, extraction: dict, send: list[dict], defects: list[dict], *, agents, catalog: dict, metrics, record: dict) -> dict:
    """Ask for a revision. If it has more definite defects than before, name them and ask once for a repair."""
    answer = agents.revise(document, extraction, send, metrics)
    found = hard_issues(answer["extraction"], document, catalog)
    if len(found) <= len(defects):
        return answer
    record["repair"] = [item["detail"] for item in found]
    feedback = [{"id": f"R{number}", "source": "python", "type": item["type"], "rule_ids": [item["rule_id"]] if item["rule_id"] else [],
                 "evidence_quote": "", "detail": item["detail"], "suggestion": "Chỉ sửa lỗi này, giữ các thay đổi khác."} for number, item in enumerate(found, 1)]
    try:
        repaired = agents.revise(document, answer["extraction"], feedback, metrics)["extraction"]
    except APIError:
        raise
    except (ValueError, OpenAIError):
        return answer
    return {**answer, "extraction": repaired}


def refine_extraction(document: str, extraction: dict, *, mode: str, agents, catalog: dict, max_rounds: int, metrics) -> dict:
    """The coordinator: decide who works next, pass messages on, and stop.

    A revision is kept only if it does not add definite defects.
    """
    discussion, rounds, outcome = Discussion(), [], "max_rounds"
    # In critic mode the Python stage has already shown the clauses left over from its own result.
    reviewed = mode in REVIEW_MODES
    mentioned = {item["text"] for item in uncovered_clauses(extraction, document)} if reviewed else set()
    conditions, notes, unrequested = None, {}, []
    for number in range(1, max_rounds + 1):
        defects = hard_issues(extraction, document, catalog)
        send = python_feedback(discussion, number, extraction, document, defects, mentioned)
        record = {"round": number, "sent": [], "accepted": None}
        rounds.append(record)
        try:
            if reviewed:
                if conditions is None:
                    conditions, notes = (agents.read_conditions(document, metrics, extraction) if mode == "self"
                                         else agents.read_conditions(document, metrics))
                report = agents.critique(document, extraction, conditions, discussion.for_critic(), unrequested, metrics)
                new, dropped = critic_feedback(discussion, number, report, extraction, document, catalog, conditions,
                                               "self" if mode == "self" else "critic")
                send += new
                record.update(condition_checks=report["condition_checks"], dropped_critic_issues=dropped,
                              unchecked_first=report.get("unchecked_first", []), unchecked=unchecked_conditions(report, conditions))
            record["sent"] = [item["id"] for item in send]
            if not send:
                incomplete = discussion.open_items(from_critic=True) or record.get("unchecked") or notes.get("never_read")
                outcome = "not_fully_reviewed" if incomplete else "approved"
                break
            answer = revise_and_repair(document, extraction, send, defects, agents=agents, catalog=catalog, metrics=metrics, record=record)
        except APIError:
            raise  # Server problem: the whole document is repeated by --resume.
        except (ValueError, OpenAIError) as exc:  # An unusable answer must not destroy the extraction we already have.
            record["error"] = str(exc) if isinstance(exc, LLMError) else type(exc).__name__
            outcome = "unusable_answer"
            break
        revised = answer["extraction"]
        record["accepted"] = len(hard_issues(revised, document, catalog)) <= len(defects)
        record["changed"] = revised != extraction
        discussion.record_replies(send, answer["replies"], number, document=document, applied=record["accepted"], changed=record["changed"])
        if not record["accepted"]:
            record["rejected_extraction"] = revised
            outcome = "revision_rejected"
            break
        if reviewed:
            unrequested = record["unrequested_changes"] = unrequested_changes(extraction, revised, send)
        extraction = revised
        if not record["changed"] and mode == "python":
            outcome = "unchanged"  # Python has no new argument. The Critic, in contrast, reads the reasons first.
            break
    remaining = hard_issues(extraction, document, catalog)
    python_feedback(discussion, len(rounds), extraction, document, remaining, mentioned | set(clause_texts(document)))
    discussion.finish()
    result = {"extraction": extraction, "rounds": rounds, "discussion": discussion.items, "outcome": outcome}
    return {**result, "conditions": conditions or [], "reading_notes": notes} if reviewed else result


def make_process(upstream: dict, *, mode: str, agents, settings, catalog: dict, max_rounds: int):
    """Return process(path) for one repetition, starting from the matching repetition of the earlier folder."""
    entries = {entry["source_file"]: entry for entry in upstream["documents"]}

    def process(path: Path):
        before = entries[path.name]

        def work(document, metrics):
            if text_hash(document) != before["document_sha256"]:
                raise LLMError("Document changed since the earlier configuration")
            if before["status"] != "succeeded":
                return {"status": "failed", "error": before["error"], "outcome": "no_extraction"}
            return refine_extraction(document, before["extraction"], mode=mode, agents=agents, catalog=catalog,
                                     max_rounds=max_rounds, metrics=metrics)

        entry, failure = record_document(path, settings, work)
        entry["metrics_history"] = [*before.get("metrics_history", []), before["metrics"]]
        return entry, failure

    return process


def load_upstream(folder: Path, expected: str) -> tuple[dict, list[dict]]:
    """Read a finished folder of the previous configuration and refuse anything that is not comparable."""
    if not (folder / MANIFEST).exists():
        raise ValueError(f"{folder} has no {MANIFEST}")
    manifest = read_json(folder / MANIFEST)
    if manifest["configuration"] != expected:
        raise ValueError(f"This mode continues from a {expected} folder, not {manifest['configuration']}")
    if manifest.get("extractor_sha256", manifest["prompt_sha256"]) != text_hash(build_system_prompt()):
        raise ValueError("The extractor prompt or field catalog changed since that folder was created; run the extractor again")
    source_dir, runs = source_folder(manifest), []
    for number in range(1, manifest["runs"] + 1):
        path = folder / f"run_{number:02d}.json"
        documents = read_json(path)["documents"] if path.exists() else []
        done = {entry["source_file"] for entry in documents if not is_infrastructure_failure(entry)}
        if done != set(manifest["sources"]):
            raise ValueError(f"Run {number} in {folder} is incomplete; finish it with --resume first")
        for entry in documents:
            if text_hash((source_dir / entry["source_file"]).read_text(encoding="utf-8-sig")) != entry["document_sha256"]:
                raise ValueError(f"{entry['source_file']} changed since that folder was created; run the extractor again")
        runs.append({"documents": documents})
    return manifest, runs


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(ROOT / ".env", override=False)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=tuple(MODES))
    parser.add_argument("--from", dest="upstream", type=Path, metavar="FOLDER", help="Finished folder of the previous configuration")
    parser.add_argument("--max-rounds", type=int, default=2, help="Feedback rounds per document")
    parser.add_argument("--delay", type=float, default=5.0, help="Seconds between LLM requests")
    parser.add_argument("--max-retries", type=int, default=5, help="Extra attempts per request after HTTP 429/503")
    parser.add_argument("--retry-wait", type=float, default=20.0, help="First wait in seconds; doubles each time, up to 180")
    parser.add_argument("--resume", type=Path, metavar="FOLDER", help="Finish only missing or 429/503 documents of an earlier folder")
    args = parser.parse_args()
    if args.max_rounds < 1 or min(args.delay, args.max_retries, args.retry_wait) < 0:
        parser.error("--max-rounds must be at least 1; --delay, --max-retries and --retry-wait must not be negative")
    if bool(args.resume) == bool(args.mode and args.upstream) or args.resume and (args.mode or args.upstream):
        parser.error("use either --mode with --from, or --resume alone")
    try:
        if args.resume:
            output_dir = args.resume
            manifest = read_json(output_dir / MANIFEST)
            if "mode" not in manifest:
                raise ValueError(f"{output_dir} was not created by experiments.refine")
        else:
            manifest = {"mode": args.mode, "upstream": str(args.upstream.resolve()), "max_rounds": args.max_rounds}
        mode = manifest["mode"]
        configuration, expected = MODES[mode]
        before, upstream_runs = load_upstream(Path(manifest["upstream"]), expected)
        settings = resolve_settings(before["provider"], before["model"])
        prompts = mode_prompts(mode)
        if args.resume:
            if manifest["prompt_sha256"] != text_hash(prompts):
                raise ValueError("A prompt or the field catalog changed since this folder was created; start a new run")
        else:
            manifest.update(dataset=before.get("dataset", "dev"), configuration=configuration, provider=before["provider"], model=before["model"], sources=before["sources"],
                            runs=before["runs"], prompt_sha256=text_hash(prompts), extractor_sha256=text_hash(build_system_prompt()))
            output_dir = HERE / "results" / f"{configuration}{'_holdout' if manifest['dataset'] == 'holdout' else ''}_{datetime.now():%Y%m%d_%H%M%S}"
            output_dir.mkdir(parents=True)
            save_json(output_dir / MANIFEST, manifest)
        sources = select_sources(source_folder(manifest), manifest["sources"])
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    catalog, pacer = load_catalog(), Pacer(args.delay)

    def run(number, client):
        agents = Agents(mode=mode, run_number=number, client=client, settings=settings, pacer=pacer, max_retries=args.max_retries, retry_wait=args.retry_wait)
        process = make_process(upstream_runs[number - 1], mode=mode, agents=agents, settings=settings, catalog=catalog,
                               max_rounds=manifest["max_rounds"])
        # Requests are paced inside Agents, so run_once itself does not wait.
        run_once(number, sources, output_dir, client=client, settings=settings, system_prompt=prompts, pacer=Pacer(0),
                 max_retries=args.max_retries, retry_wait=args.retry_wait, configuration=configuration, process=process)

    return run_all(run, output_dir=output_dir, runs=manifest["runs"], sources=sources, settings=settings,
                   resume_command=f"python -m experiments.refine --resume {output_dir}")


if __name__ == "__main__":
    raise SystemExit(main())
