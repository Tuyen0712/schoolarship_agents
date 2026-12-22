"""Score extraction runs against the hand-written rules. Reads gold data; makes no LLM calls.

Decisions are "according to the provided document, deadlines excluded", so that rule errors are
visible instead of being hidden by coverage_complete=false or manual deadline checks.
"""

import argparse
from collections import Counter
from difflib import SequenceMatcher
import json
from pathlib import Path
from statistics import mean, stdev
import sys
from types import SimpleNamespace

from experiments.llm_retry import is_infrastructure_call, is_infrastructure_failure
from experiments.python_checks import canonical_condition, norm_text, prepare_extraction, uncovered_clauses
from experiments.rule_schema import HERE, load_catalog, text_hash
from scholarship_extractor.rules import StudentProfile, combine, student_value
from scholarship_extractor.validation import validate_student

ROOT = HERE.parent
HOLDOUT = HERE / "holdout"
# Unseen sets for final evaluations. holdout2 was written after the first one had been studied.
HOLDOUTS = {"holdout": HOLDOUT, "holdout2": HERE / "holdout2"}
STATUS = {"pass": "eligible", "fail": "ineligible", "unknown": "needs_review"}
# Errors that plain Python always finds. A missing_rule is also findable when its clause is quoted by no rule.
PYTHON_DETECTABLE = {"document_failed", "ungrounded_quote", "invalid_rule", "invented_scale", "invalid_tree", "orphan_rule"}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def evaluate_condition(condition, value, kind: str) -> str:
    if value is None or condition is None:
        return "unknown"
    operator = condition[0]
    if operator == "is":
        return "unknown" if type(value) is not bool else "pass" if value is condition[1] else "fail"
    if kind == "number":
        if type(value) not in {int, float}:
            return "unknown"
        value = float(value)
    else:
        if not isinstance(value, str) or not value.strip():
            return "unknown"
        value = norm_text(value)
    if operator == "minimum":
        passed = value >= condition[1]
    elif operator == "maximum":
        passed = value <= condition[1]
    elif operator == "between":
        passed = condition[1] <= value <= condition[2]
    else:
        passed = (value in condition[1]) == (operator == "in")
    return "pass" if passed else "fail"


# ---------- Gold ----------

def gold_values(expected) -> list[str]:
    items = expected if isinstance(expected, list) else [expected]
    return [str(item).lower() if isinstance(item, bool) else str(item) for item in items]


def load_gold(policies: list[dict], field_map: dict, catalog: dict) -> dict:
    gold = {}
    for policy in policies:
        source = policy["source_file"]
        if source in field_map["excluded_sources"]:
            continue
        mapping = {**field_map["general"], **field_map["scoped"].get(source, {})}
        inverse = {student_field: name for name, student_field in mapping.items()}
        rules, other_fields = {}, {}
        for raw in policy["rules"]:
            if raw.get("unit") == "date":
                continue
            key = f"{source}/{raw['id']}"
            override = field_map["rule_overrides"].get(key)
            name = override["field"] if override else inverse.get(raw["student_field"])
            if raw["condition_type"] != "mandatory":
                if name:
                    other_fields.setdefault(name, set()).add(raw["condition_type"])
                continue
            if name is None:
                raise ValueError(f"No neutral field name for gold rule {key}")
            manual = raw["operator"] == "manual"
            operator = override["operator"] if override else raw["operator"]
            values = override["values"] if override else gold_values(raw["expected"])
            condition = None if manual else canonical_condition(catalog[name], operator, values)
            if not manual and condition is None:
                raise ValueError(f"Gold rule {key} cannot be compared")
            alternatives = [(item["field"], canonical_condition(catalog[item["field"]], item["operator"], item["values"]))
                            for item in field_map["alternatives"].get(key, [])]
            rules[raw["id"]] = {"id": raw["id"], "field": name, "manual": manual, "condition": condition,
                                "gpa_scale": raw.get("gpa_scale"), "alternatives": alternatives,
                                "evidence": (raw["evidence_quote"], raw["evidence_span"])}
        gold[source] = {
            "name": policy["scholarship_name"], "rules": rules, "other_fields": other_fields, "mapping": mapping,
            "groups": {group["id"]: group for group in policy["groups"]}, "root": policy["root_group"],
        }
    return gold


def load_holdout(catalog: dict, folder: Path = HOLDOUT) -> tuple[dict, list[dict], dict]:
    """Answers and students of the unseen scholarships, written directly with the neutral field names."""
    data = read_json(folder / "answers.json")
    gold = {}
    for item in data["scholarships"]:
        source, rules, other_fields = item["source_file"], {}, {}
        for raw in item["rules"]:
            if raw["condition_type"] != "mandatory":
                other_fields.setdefault(raw["field"], set()).add(raw["condition_type"])
                continue
            manual = raw["operator"] == "manual"
            condition = None if manual else canonical_condition(catalog[raw["field"]], raw["operator"], raw["values"])
            if not manual and condition is None:
                raise ValueError(f"Gold rule {source}/{raw['id']} cannot be compared")
            alternatives = [(other["field"], canonical_condition(catalog[other["field"]], other["operator"], other["values"]))
                            for other in raw.get("alternatives", [])]
            rules[raw["id"]] = {"id": raw["id"], "field": raw["field"], "manual": manual, "condition": condition, "gpa_scale": raw.get("gpa_scale"),
                                "alternatives": alternatives, "evidence": (raw["evidence_span"], raw["evidence_span"])}
        gold[source] = {"name": item["scholarship_name"], "rules": rules, "other_fields": other_fields,
                        "mapping": {name: (source, name) for name in catalog},
                        "groups": {group["id"]: group for group in item["groups"]}, "root": item["root_group"]}
    students = [{"profile": SimpleNamespace(id=student["id"], gpa_scale=student["values"].get("gpa_scale")), "unusable": set(),
                 "values": {**{(source, name): value for source in gold for name, value in student["values"].items()},
                            **{(source, name): value for source, values in student.get("by_source", {}).items() for name, value in values.items()}}}
                for student in data["students"]]
    return gold, students, data["complexity"]


# ---------- Extracted rules ----------

def join_conditions(first, second):
    """Combine two conditions on one field that must both hold; None when there is no single form."""
    if first[0] == second[0] == "not_in":
        return ("not_in", first[1] | second[1])
    if {first[0], second[0]} == {"minimum", "maximum"}:
        low, high = (first[1], second[1]) if first[0] == "minimum" else (second[1], first[1])
        return ("between", low, high) if low <= high else None
    return None


def merge_equivalent_rules(prepared: dict) -> dict:
    """Treat "not A" AND "not B" like "not in {A, B}", and min AND max like one range.

    Only direct members of the same AND group are merged, so the meaning never changes.
    """
    if not prepared["tree_valid"]:
        return prepared
    uses = Counter(member for group in prepared["groups"].values() for member in group["members"])
    rules, groups, removed = dict(prepared["rules"]), {}, set()
    for group_id, group in prepared["groups"].items():
        kept, first_by_field = [], {}
        for member in group["members"]:
            rule = rules.get(member)
            mergeable = (group["operator"] == "AND" and member in prepared["mandatory"] and uses[member] == 1
                         and rule["grounded"] and rule["condition"] is not None
                         and rule["condition"][0] in {"not_in", "minimum", "maximum"})
            if mergeable:
                key = (rule["field"], rule["gpa_scale"], rule["condition"][0] == "not_in")
                target = first_by_field.setdefault(key, member)
                merged = None if target == member else join_conditions(rules[target]["condition"], rule["condition"])
                if merged is not None:
                    rules[target] = {**rules[target], "condition": merged}
                    removed.add(member)
                    continue
            kept.append(member)
        groups[group_id] = {**group, "members": kept}
    return {**prepared, "rules": {key: rule for key, rule in rules.items() if key not in removed},
            "groups": groups, "mandatory": prepared["mandatory"] - removed}


def over_interprets(gold_rule: dict, rule: dict, catalog: dict) -> bool:
    """The gold leaves the condition to a human, but the extraction turned it into a concrete threshold or list.

    Boolean fields are not counted: "equals true" only names the condition and adds no cut-off.
    """
    return gold_rule["manual"] and rule["condition"] is not None and catalog[rule["field"]]["type"] != "boolean"


def same_condition(gold_rule: dict, rule: dict) -> bool:
    if rule["condition"] is None:
        return False
    if gold_rule["field"] == rule["field"] and gold_rule["condition"] == rule["condition"]:
        return rule["field"] != "gpa" or gold_rule["gpa_scale"] == rule["gpa_scale"]
    return (rule["field"], rule["condition"]) in gold_rule["alternatives"]


def shared_text(gold_rule: dict, rule: dict) -> float:
    """How much of the shorter text both quotes share. Only "other" needs it: its name says nothing about the condition."""
    span, quote = gold_rule["evidence"][1], rule["quote"]
    size = SequenceMatcher(None, span, quote, autojunk=False).find_longest_match().size
    return size / min(len(span), len(quote)) if span and quote else 0.0


def match_rules(gold_rules: dict, rules: dict, mandatory: set, catalog: dict) -> dict:
    """Greedy one-to-one matching: exact first, then same field and operator, then same field."""
    candidates = []
    for gold_index, gold_rule in enumerate(gold_rules.values()):
        for index, rule_id in enumerate(key for key in rules if key in mandatory):
            rule, shared = rules[rule_id], 0.0
            if gold_rule["field"] == rule["field"] == "other":
                shared = shared_text(gold_rule, rule)
                if shared < 0.5:
                    continue
            if same_condition(gold_rule, rule):
                level = 3
            elif gold_rule["field"] != rule["field"]:
                continue
            elif gold_rule["manual"]:
                level = 3 if rule["valid"] and not over_interprets(gold_rule, rule, catalog) else 1
            else:
                level = 2 if rule["condition"] and rule["condition"][0] == gold_rule["condition"][0] else 1
            candidates.append((-level, -shared, gold_index, index, gold_rule["id"], rule_id))
    matches, taken = {}, set()
    for negative, _, _, _, gold_id, rule_id in sorted(candidates):
        if gold_id not in matches and rule_id not in taken:
            matches[gold_id] = {"rule_id": rule_id, "exact": negative == -3}
            taken.add(rule_id)
    return matches


# ---------- Logic trees ----------

def canonical_tree(node: str, groups: dict, leaf):
    """Flatten nested groups with the same operator and collapse one-member groups."""
    if node not in groups:
        name = leaf(node)
        return None if name is None else ("leaf", name)
    operator, members = groups[node]["operator"], set()
    for child in groups[node]["members"]:
        item = canonical_tree(child, groups, leaf)
        if item is None:
            continue
        members.update(item[1] if item[0] == operator else [item])
    if not members:
        return None
    return next(iter(members)) if len(members) == 1 else (operator, frozenset(members))


def collect_or(tree) -> set:
    if tree is None or tree[0] == "leaf":
        return set()
    found = {tree} if tree[0] == "OR" else set()
    for child in tree[1]:
        found |= collect_or(child)
    return found


def tree_leaves(tree) -> list[str]:
    if tree is None:
        return []
    if tree[0] == "leaf":
        return [tree[1]]
    return sorted(name for child in tree[1] for name in tree_leaves(child))


def tree_status(node: str, groups: dict, leaf_status):
    if node not in groups:
        return leaf_status(node)
    statuses = [status for status in (tree_status(child, groups, leaf_status) for child in groups[node]["members"]) if status]
    return combine(groups[node]["operator"], statuses) if statuses else None


# ---------- Decisions ----------

def load_students(payloads: list[dict]) -> list[dict]:
    students = []
    for payload in payloads:
        profile, report = validate_student(payload)
        if profile is None:
            raise ValueError(f"Student profile {payload.get('id')} does not match the schema")
        # Wrong or contradictory data is unknown, exactly as in the production engine.
        unusable = {item["field"] for item in report["fields"] if item["requires_review"]}
        students.append({"profile": profile, "unusable": unusable})
    return students


def rule_status(rule: dict, mapping: dict, student: dict, catalog: dict) -> str:
    student_field = mapping.get(rule["field"])
    if rule["manual"] or rule["condition"] is None or student_field is None or student_field in student["unusable"]:
        return "unknown"
    profile: StudentProfile = student["profile"]
    if rule["field"] == "gpa" and (rule["gpa_scale"] is None or profile.gpa_scale != rule["gpa_scale"]):
        return "unknown"
    value = student["values"].get(student_field) if "values" in student else student_value(profile, student_field)
    return evaluate_condition(rule["condition"], value, catalog[rule["field"]]["type"])


def gold_decision(gold: dict, student: dict, catalog: dict) -> str:
    rules = gold["rules"]
    status = tree_status(gold["root"], gold["groups"], lambda node: rule_status(rules[node], gold["mapping"], student, catalog) if node in rules else None)
    return STATUS[status or "unknown"]


def predicted_decision(gold: dict, prepared: dict, matches: dict, student: dict, catalog: dict) -> str:
    if not prepared["tree_valid"] or not prepared["mandatory"]:
        return "needs_review"
    by_rule = {match["rule_id"]: (gold["rules"][gold_id], match["exact"]) for gold_id, match in matches.items()}

    def leaf(node):
        if node not in prepared["mandatory"]:
            return None
        rule = prepared["rules"][node]
        if not rule["grounded"]:
            return "unknown"
        gold_rule, exact = by_rule.get(node, (None, False))
        # An exact match includes manual gold rules, which stay unknown on both sides.
        if gold_rule is not None and exact:
            return rule_status(gold_rule, gold["mapping"], student, catalog)
        return rule_status(rule, gold["mapping"], student, catalog)

    return STATUS[tree_status(prepared["root"], prepared["groups"], leaf) or "unknown"]


# ---------- Scoring ----------

def ratio(numerator: int, denominator: int):
    return round(numerator / denominator, 4) if denominator else None


def score_document(source: str, gold: dict, entry: dict, document: str, catalog: dict) -> dict:
    gold_rules = gold["rules"]
    gold_or = collect_or(canonical_tree(gold["root"], gold["groups"], lambda node: node if node in gold_rules else None))
    counts = Counter(gold_rules=len(gold_rules), gold_auto=sum(not rule["manual"] for rule in gold_rules.values()), gold_or=len(gold_or))
    errors = []

    def error(kind, gold_id=None, rule_id=None, detail="", python_can_flag=None):
        errors.append({"source_file": source, "type": kind, "gold_rule_id": gold_id, "rule_id": rule_id, "detail": detail,
                       "gold_span": gold_rules[gold_id]["evidence"][1] if gold_id else "",
                       "python_can_flag": kind in PYTHON_DETECTABLE if python_can_flag is None else python_can_flag})

    if entry["status"] != "succeeded":
        error("document_failed", detail=entry["error"] or "")
        return {"counts": counts, "errors": errors, "prepared": None, "matches": {}, "warnings": []}
    prepared = merge_equivalent_rules(prepare_extraction(entry["extraction"], document, catalog))
    warnings = [{**item, "useful": False} for item in uncovered_clauses(entry["extraction"], document)]

    def flagged_by_coverage(gold_rule):
        """Does the check for unquoted clauses point at the text of this missing condition?"""
        quote, span = gold_rule["evidence"]
        start = document.find(quote)
        if start < 0:
            return False
        start += quote.find(span)
        hits = [item for item in warnings if item["start"] < start + len(span) and start < item["end"]]
        for item in hits:
            item["useful"] = True
        return bool(hits)

    for issue in prepared["issues"]:
        error(issue["type"], rule_id=issue["rule_id"], detail=issue["detail"])
    rules, mandatory = prepared["rules"], prepared["mandatory"]
    matches = match_rules(gold_rules, rules, mandatory, catalog)
    counts.update(quotes=len(prepared["quotes"]), quotes_ok=sum(prepared["quotes"]), extracted=len(mandatory),
                  found=len(matches), correct=sum(match["exact"] for match in matches.values()))
    non_mandatory = {}
    for rule in rules.values():
        if rule["condition_type"] != "mandatory":
            non_mandatory.setdefault(rule["field"], rule)
    for gold_id, gold_rule in gold_rules.items():
        match = matches.get(gold_id)
        if match is None:
            other = non_mandatory.get(gold_rule["field"])
            if other:
                error("wrong_condition_type", gold_id, other["id"], f"Điều kiện bắt buộc bị ghi là {other['condition_type']}")
            else:
                error("missing_rule", gold_id, detail=gold_rule["field"], python_can_flag=flagged_by_coverage(gold_rule))
            continue
        rule = rules[match["rule_id"]]
        if gold_rule["manual"]:
            if over_interprets(gold_rule, rule, catalog):
                error("over_interpretation", gold_id, rule["id"], f"nguồn chưa đủ rõ, cần người xét; trích {describe(rule)}")
            continue
        operator_ok = match["exact"] or bool(rule["condition"]) and rule["condition"][0] == gold_rule["condition"][0]
        counts["compared"] += 1
        counts["operator_ok"] += operator_ok
        counts["value_ok"] += match["exact"]
        if not match["exact"]:
            # An invalid rule is already reported; do not count the same problem twice.
            if rule["valid"]:
                error("wrong_value" if operator_ok else "wrong_operator", gold_id, rule["id"],
                      f"đáp án {describe(gold_rule)}; trích {describe(rule)}")
    matched_rules = {match["rule_id"] for match in matches.values()}
    for rule_id in sorted(mandatory - matched_rules):
        kinds = gold["other_fields"].get(rules[rule_id]["field"])
        if kinds:
            error("wrong_condition_type", rule_id=rule_id, detail=f"{rules[rule_id]['field']} thuộc loại {', '.join(sorted(kinds))}, không phải bắt buộc")
        else:
            error("extra_rule", rule_id=rule_id, detail=rules[rule_id]["field"])
    if prepared["tree_valid"]:
        names = {match["rule_id"]: gold_id for gold_id, match in matches.items()}
        extracted_or = collect_or(canonical_tree(prepared["root"], prepared["groups"],
                                                 lambda node: names.get(node, f"extra:{node}") if node in mandatory else None))
    else:
        extracted_or = set()
    counts["or_ok"] = len(gold_or & extracted_or)
    counts["or_extra"] = len(extracted_or - gold_or)
    for tree in gold_or - extracted_or:
        error("wrong_logic", detail="Nhóm OR thiếu hoặc khác cấu trúc: " + ", ".join(tree_leaves(tree)))
    for tree in extracted_or - gold_or:
        error("wrong_logic", detail="Nhóm OR không có trong đáp án: " + ", ".join(tree_leaves(tree)))
    return {"counts": counts, "errors": errors, "prepared": prepared, "matches": matches, "warnings": warnings}


def describe(rule: dict) -> str:
    if rule["condition"] is None:
        return f"{rule['field']} manual"
    parts = [", ".join(map(str, sorted(part, key=str)))[:120] if isinstance(part, frozenset) else str(part) for part in rule["condition"][1:]]
    scale = f" /{rule['gpa_scale']}" if rule["field"] == "gpa" else ""
    return f"{rule['field']} {rule['condition'][0]} {' - '.join(parts)}{scale}"


def extraction_metrics(counts: Counter) -> dict:
    precision = ratio(counts["correct"], counts["extracted"])
    completeness = ratio(counts["correct"], counts["gold_rules"])
    f1 = None
    if precision is not None and completeness is not None:
        f1 = round(2 * precision * completeness / (precision + completeness), 4) if precision + completeness else 0.0
    return {
        "evidence_grounding": ratio(counts["quotes_ok"], counts["quotes"]),
        "rule_completeness": completeness, "rule_detection": ratio(counts["found"], counts["gold_rules"]),
        "rule_precision": precision, "rule_f1": f1,
        "operator_accuracy": ratio(counts["operator_ok"], counts["compared"]),
        "value_accuracy": ratio(counts["value_ok"], counts["compared"]),
        "logic_accuracy": ratio(counts["or_ok"], counts["gold_or"]),
    }


def eligibility_metrics(pairs: list[dict]) -> dict:
    labels = tuple(STATUS.values())
    f1_scores = []
    for label in labels:
        true_positive = sum(pair["gold"] == label == pair["predicted"] for pair in pairs)
        total = sum(pair["gold"] == label for pair in pairs) + sum(pair["predicted"] == label for pair in pairs)
        if total:
            f1_scores.append(2 * true_positive / total)
    unknown = [pair for pair in pairs if pair["gold"] == "needs_review"]
    decided = [pair for pair in pairs if pair["gold"] != "needs_review"]
    return {
        "eligibility_accuracy": ratio(sum(pair["gold"] == pair["predicted"] for pair in pairs), len(pairs)),
        "eligibility_macro_f1": round(mean(f1_scores), 4) if f1_scores else None,
        "unknown_recall": ratio(sum(pair["predicted"] == "needs_review" for pair in unknown), len(unknown)),
        "unnecessary_unknown_rate": ratio(sum(pair["predicted"] == "needs_review" for pair in decided), len(decided)),
        "false_eligible": sum(pair["predicted"] == "eligible" != pair["gold"] for pair in pairs),
        "false_ineligible": sum(pair["predicted"] == "ineligible" != pair["gold"] for pair in pairs),
        "pairs": len(pairs),
    }


def usage(entry: dict) -> dict:
    """Time and tokens of real answers; waiting and refused 429/503 requests are counted separately."""
    metrics = entry["metrics"]
    calls = metrics.get("api_calls")
    if calls is not None:  # Later configurations continue from an earlier one, so its cost belongs to them too.
        calls = [call for item in [*entry.get("metrics_history", []), metrics] for call in item["api_calls"]]
    if not calls:
        return {"seconds": metrics["duration_seconds"], "llm_calls": metrics["llm_calls"],
                "total_tokens": metrics["token_totals"]["total_tokens"], "server_retries": 0}
    answered = [call for call in calls if not is_infrastructure_call(call)]  # Includes answers that could not be parsed.
    tokens = [call["tokens"]["total_tokens"] for call in answered]
    return {"seconds": sum(call["duration_seconds"] for call in answered), "llm_calls": len(answered),
            "total_tokens": sum(tokens) if tokens and all(value is not None for value in tokens) else None,
            "server_retries": len(calls) - len(answered)}


def score_run(run: dict, gold: dict, students: list[dict], catalog: dict, source_dir: Path, complexity: dict) -> dict | None:
    """Score one repetition. Documents without an answer because of the server are excluded, not marked wrong."""
    level_of = {source: level for level, sources in complexity.items() for source in sources}
    documents, errors, pairs, warnings = [], [], [], []
    excluded = [{"run": run["run"], "source_file": entry["source_file"], "error": entry["error"]}
                for entry in run["documents"] if is_infrastructure_failure(entry)]
    usable = [entry for entry in run["documents"] if not is_infrastructure_failure(entry)]
    if not usable:
        return None
    for entry in usable:
        source = entry["source_file"]
        if source not in gold:
            raise ValueError(f"No gold rules for {source}")
        document = (source_dir / source).read_text(encoding="utf-8-sig")
        if text_hash(document) != entry["document_sha256"]:
            raise ValueError(f"{source} changed after extraction; rerun the extractor before scoring")
        scored = score_document(source, gold[source], entry, document, catalog)
        errors.extend(scored["errors"])
        warnings.extend({"source_file": source, "text": item["text"], "useful": item["useful"]} for item in scored["warnings"])
        degree = next((rule for rule in gold[source]["rules"].values() if rule["field"] == "target_degree"), None)
        for student in students:
            prediction = ("needs_review" if scored["prepared"] is None else
                          predicted_decision(gold[source], scored["prepared"], scored["matches"], student, catalog))
            pairs.append({
                "student_id": student["profile"].id, "source_file": source, "complexity": level_of.get(source, "unlabelled"),
                "degree_matched": degree is None or rule_status(degree, gold[source]["mapping"], student, catalog) != "fail",
                "gold": gold_decision(gold[source], student, catalog), "predicted": prediction,
            })
        documents.append({"source_file": source, "complexity": level_of.get(source, "unlabelled"), "status": entry["status"],
                          "counts": dict(scored["counts"]), "metrics": extraction_metrics(scored["counts"]), **usage(entry)})

    def summarize(selected_documents, selected_pairs):
        counts = sum((Counter(item["counts"]) for item in selected_documents), Counter())
        matched = [pair for pair in selected_pairs if pair["degree_matched"]]
        token_values = [item["total_tokens"] for item in selected_documents]
        return {
            **extraction_metrics(counts), **eligibility_metrics(matched),
            "eligibility_accuracy_all_pairs": eligibility_metrics(selected_pairs)["eligibility_accuracy"],
            "failed_documents": sum(item["status"] != "succeeded" for item in selected_documents),
            "seconds_per_document": round(mean(item["seconds"] for item in selected_documents), 3),
            "llm_calls": sum(item["llm_calls"] for item in selected_documents),
            "total_tokens": sum(token_values) if all(value is not None for value in token_values) else None,
            "server_retries": sum(item["server_retries"] for item in selected_documents),
        }

    levels = {level: summarize([item for item in documents if item["complexity"] == level], [pair for pair in pairs if pair["complexity"] == level])
              for level in complexity if any(item["complexity"] == level for item in documents)}
    kinds = Counter(item["type"] for item in errors)
    return {
        "run": run["run"], "overall": summarize(documents, pairs), "by_complexity": levels, "documents": documents,
        "error_counts": dict(kinds), "python_detectable_errors": sum(item["python_can_flag"] for item in errors),
        "semantic_errors": sum(not item["python_can_flag"] for item in errors),
        "excluded": excluded, "coverage_warnings": warnings,
        "errors": errors, "wrong_pairs": [pair for pair in pairs if pair["gold"] != pair["predicted"]],
    }


def aggregate(items: list[dict]) -> dict:
    result = {}
    for key in items[0]:
        values = [item[key] for item in items if item[key] is not None]
        result[key] = None if not values else {"mean": round(mean(values), 4), "stdev": round(stdev(values), 4) if len(values) > 1 else None,
                                               "min": min(values), "max": max(values), "n": len(values)}
    return result


ROWS = [
    ("evidence_grounding", "Evidence Grounding", True), ("rule_completeness", "Rule Completeness (đúng hoàn toàn)", True),
    ("rule_detection", "Rule Detection (có nhận ra điều kiện)", True), ("rule_precision", "Rule Precision", True),
    ("rule_f1", "Rule F1", True), ("operator_accuracy", "Đúng toán tử", True), ("value_accuracy", "Đúng toán tử và giá trị", True),
    ("logic_accuracy", "Logic Accuracy (nhóm OR)", True), ("eligibility_accuracy", "Eligibility Accuracy (đúng bậc học)", True),
    ("eligibility_accuracy_all_pairs", "Eligibility Accuracy (mọi cặp)", True), ("eligibility_macro_f1", "Eligibility Macro-F1 (đúng bậc học)", True),
    ("unknown_recall", "Giữ đúng needs_review", True), ("unnecessary_unknown_rate", "needs_review không cần thiết", True),
    ("false_eligible", "Kết luận đủ nhưng sai (cặp)", False), ("false_ineligible", "Kết luận trượt nhưng sai (cặp)", False),
    ("failed_documents", "Tài liệu LLM trả kết quả hỏng", False), ("seconds_per_document", "Giây mỗi tài liệu, không tính chờ", False),
    ("llm_calls", "Số lần gọi LLM có trả lời mỗi lượt", False), ("total_tokens", "Token mỗi lượt", False),
    ("server_retries", "Số lần gọi lại do 429/503", False),
]


def show(value, percent: bool) -> str:
    if value is None:
        return "không đo được"
    scale = 100 if percent else 1
    text = f"{value['mean'] * scale:.1f}" + ("%" if percent else "")
    return text if value["stdev"] is None else f"{text} ± {value['stdev'] * scale:.1f}"


def render_markdown(report: dict) -> str:
    levels = list(report["by_complexity"])
    lines = [f"# Kết quả: {report['configuration']}", "",
             f"Bộ dữ liệu: {report['dataset']}. Model: {report['provider']}/{report['model']}. Số lượt: {len(report['runs'])}.", "",
             "Quyết định được tính theo tài liệu đã cung cấp, không xét hạn nộp. Đáp án là bộ luật viết tay, cần được rà soát độc lập trước khi dùng trong báo cáo.", ""]
    if not report["complete"]:
        lines += [f"**CHƯA ĐỦ DỮ LIỆU:** {len(report['excluded'])} lần trích bị lỗi máy chủ đã được loại khỏi điểm, hoặc có lượt chưa chạy xong. "
                  "Các lượt không cùng bộ tài liệu nên chưa dùng số này để so sánh. Chạy `--resume` rồi chấm lại.", ""]
    lines += ["| Tiêu chí | Tổng | " + " | ".join(levels) + " |", "|---" * (len(levels) + 2) + "|"]
    for key, label, percent in ROWS:
        cells = [show(report["overall"][key], percent)] + [show(report["by_complexity"][level][key], percent) for level in levels]
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines += ["", "## Theo từng học bổng, cộng qua mọi lượt", "",
              "| Học bổng | Mức | Số lần trích | Completeness | Precision | Nhóm OR đúng |", "|---|---|---|---|---|---|"]
    for item in report["by_document"]:
        metrics, counts = item["metrics"], item["counts"]
        cells = [f"{metrics[key] * 100:.1f}%" if metrics[key] is not None else "không đo được" for key in ("rule_completeness", "rule_precision")]
        logic = f"{counts.get('or_ok', 0)}/{counts['gold_or']}" if counts.get("gold_or") else "không có"
        lines.append(f"| {item['source_file']} | {item['complexity']} | {item['extractions']} | {cells[0]} | {cells[1]} | {logic} |")
    lines += ["", "## Loại lỗi, cộng qua mọi lượt", "",
              "| Loại lỗi | Số lỗi | Python phát hiện được | Cần kiểm tra ngữ nghĩa |", "|---|---|---|---|"]
    found_by_python = Counter(item["type"] for run in report["runs"] for item in run["errors"] if item["python_can_flag"])
    for kind, count in sorted(report["error_counts"].items(), key=lambda item: -item[1]):
        lines.append(f"| {kind} | {count} | {found_by_python[kind]} | {count - found_by_python[kind]} |")
    warnings = [item for run in report["runs"] for item in run["coverage_warnings"]]
    lines += ["", f"Tổng: {report['python_detectable_errors']} lỗi Python phát hiện được, {report['semantic_errors']} lỗi cần kiểm tra ngữ nghĩa.", "",
              f"Kiểm tra câu chưa được trích dẫn đưa ra {len(warnings)} cảnh báo, trong đó {sum(item['useful'] for item in warnings)} "
              "cảnh báo chỉ đúng chỗ có điều kiện bị sót.", "",
              "## Chi tiết lỗi", "", "| Lượt | Tài liệu | Loại | Luật đáp án | Luật trích | Python thấy | Chi tiết |", "|---|---|---|---|---|---|---|"]
    for run in report["runs"]:
        for item in run["errors"]:
            detail = str(item["detail"]).replace("|", "/").replace("\n", " ")
            lines.append(f"| {run['run']} | {item['source_file']} | {item['type']} | {item['gold_rule_id'] or ''} | {item['rule_id'] or ''} | "
                         f"{'có' if item['python_can_flag'] else 'không'} | {detail} |")
    if report["excluded"]:
        lines += ["", "## Bị loại khỏi điểm do lỗi máy chủ", "", "| Lượt | Tài liệu |", "|---|---|"]
        lines += [f"| {item['run']} | {item['source_file']} |" for item in report["excluded"]]
    return "\n".join(lines) + "\n"


def pool_documents(runs: list[dict]) -> list[dict]:
    """Add the counts of every repetition, so each scholarship shows its typical errors."""
    grouped = {}
    for run in runs:
        for item in run["documents"]:
            grouped.setdefault(item["source_file"], []).append(item)
    pooled = []
    for source, items in grouped.items():
        counts = sum((Counter(item["counts"]) for item in items), Counter())
        pooled.append({"source_file": source, "complexity": items[0]["complexity"], "extractions": len(items),
                       "counts": dict(counts), "metrics": extraction_metrics(counts)})
    return pooled


def evaluate_folder(folder: Path, *, source_dir: Path, students_path: Path, policies_path: Path) -> dict:
    runs = [read_json(path) for path in sorted(folder.glob("run_*.json"))]
    if not runs:
        raise ValueError(f"No run_*.json files in {folder}")
    identity = {(run["configuration"], run["provider"], run["model"], run["prompt_sha256"]) for run in runs}
    if len(identity) != 1:
        raise ValueError("All runs in one folder must share configuration, model and prompt")
    manifest = read_json(folder / "manifest.json") if (folder / "manifest.json").exists() else None
    expected_sources = set(manifest["sources"]) if manifest else {entry["source_file"] for run in runs for entry in run["documents"]}
    complete = (len(runs) >= (manifest["runs"] if manifest else len(runs)) and
                all({entry["source_file"] for entry in run["documents"] if not is_infrastructure_failure(entry)} == expected_sources for run in runs))
    catalog, dataset = load_catalog(), (manifest or {}).get("dataset", "dev")
    if dataset in HOLDOUTS:
        gold, students, complexity = load_holdout(catalog, HOLDOUTS[dataset])
        source_dir = HOLDOUTS[dataset] / "sources"
    else:
        field_map = read_json(HERE / "field_map.json")
        gold = load_gold(read_json(policies_path), field_map, catalog)
        students, complexity = load_students(read_json(students_path)), field_map["complexity"]
    results = [score_run(run, gold, students, catalog, source_dir, complexity) for run in runs]
    scored = [item for item in results if item is not None]
    if not scored:
        raise ValueError("Every extraction in this folder failed on the server side; nothing can be scored")
    excluded = [{"run": run["run"], "source_file": entry["source_file"], "error": entry["error"]}
                for run in runs for entry in run["documents"] if is_infrastructure_failure(entry)]
    levels = [level for level in complexity if any(level in item["by_complexity"] for item in scored)]
    kinds = sum((Counter(item["error_counts"]) for item in scored), Counter())
    return {
        "dataset": dataset, "configuration": runs[0]["configuration"], "provider": runs[0]["provider"], "model": runs[0]["model"],
        "decision_scope": "document-only, deadlines excluded", "oracle_status": "hand_written_rules_require_independent_review",
        "complete": complete, "excluded": excluded,
        "overall": aggregate([item["overall"] for item in scored]),
        "by_complexity": {level: aggregate([item["by_complexity"][level] for item in scored if level in item["by_complexity"]]) for level in levels},
        "by_document": pool_documents(scored),
        "error_counts": dict(kinds), "python_detectable_errors": sum(item["python_detectable_errors"] for item in scored),
        "semantic_errors": sum(item["semantic_errors"] for item in scored), "runs": scored,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Folder created by experiments.rule_extractor or experiments.refine")
    parser.add_argument("--source-dir", type=Path, default=ROOT / "dataset")
    parser.add_argument("--students", type=Path, default=ROOT / "dataset/student_profile/students_mock_data.json")
    parser.add_argument("--policies", type=Path, default=ROOT / "data/rules/scholarship_rules.json")
    args = parser.parse_args()
    try:
        report = evaluate_folder(args.folder, source_dir=args.source_dir, students_path=args.students, policies_path=args.policies)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"Evaluation failed: {type(exc).__name__}: {exc}\n")
    (args.folder / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown = render_markdown(report)
    (args.folder / "report.md").write_text(markdown, encoding="utf-8")
    print(markdown.split("## Chi tiết lỗi")[0])
    print(f"Saved report.json and report.md to {args.folder}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
