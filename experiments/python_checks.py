"""Deterministic checks that need no gold data and no LLM call.

They show how much plain Python can catch before a Critic Agent is considered. evaluate.py and
refine.py share this module, so it must never read gold rules or student profiles.
"""

import re
import unicodedata

# Lines that describe the scholarship or its source rather than who can apply.
SKIPPED_LABELS = {"Tên", "Đơn vị", "Quốc gia", "Quyền lợi", "Hạn", "Nguồn", "Nguồn bổ sung", "Ghi chú nguồn", "Thời điểm thu thập"}
NO_REQUIREMENT = re.compile(r"^Không (?:nêu|công bố|có ngưỡng)")
MIN_COVERAGE = 0.5
ROOT_WRAPPER = "__root__"
SCALE_IN_QUOTE = re.compile(r"\d\s*/\s*\d|%|\bthang\b", re.IGNORECASE)


def eligibility_clauses(document: str) -> list[tuple[int, int, str]]:
    """Split eligibility lines into clauses at sentence ends and semicolons, keeping positions."""
    clauses, offset = [], 0
    for line in document.splitlines(keepends=True):
        text = line.rstrip("\r\n")
        label, separator, _ = text.partition(": ")
        start = len(label) + len(separator) if separator and len(label) <= 40 else 0
        if not (separator and label in SKIPPED_LABELS):
            position = start
            for piece in re.split(r"(?<=[.;])\s+", text[start:]):
                begin = text.index(piece, position)
                position = begin + len(piece)
                if piece.strip() and not NO_REQUIREMENT.match(piece):
                    clauses.append((offset + begin, offset + position, piece))
        offset += len(line)
    return clauses


def uncovered_clauses(extraction: dict, document: str) -> list[dict]:
    """Clauses that no rule quotes. A warning to look again, not proof of a missing condition."""
    covered = bytearray(len(document))
    for rule in extraction["rules"]:
        quote = rule["evidence_quote"]
        if not quote.strip():
            continue
        position = document.find(quote)
        while position >= 0:
            covered[position:position + len(quote)] = b"\x01" * len(quote)
            position = document.find(quote, position + 1)
    warnings = []
    for start, end, text in eligibility_clauses(document):
        positions = [index for index in range(start, end) if not document[index].isspace()]
        if sum(covered[index] for index in positions) < MIN_COVERAGE * len(positions):
            warnings.append({"start": start, "end": end, "text": text})
    return warnings


def norm_text(value) -> str:
    return " ".join(unicodedata.normalize("NFC", str(value)).casefold().split())


def to_number(text: str):
    text = text.strip()
    return float(text.replace(",", ".")) if re.fullmatch(r"-?\d+(?:[.,]\d+)?", text) else None


def canonical_condition(entry: dict, operator: str, values: list[str]):
    """Return one comparable form, or None when the operator and values cannot be used."""
    if not values:
        return None
    kind = entry["type"]
    single = len(values) == 1
    if operator in {"equals", "not_equals"} and not single:
        return None
    if kind == "boolean":
        parsed = {"true": True, "false": False}.get(norm_text(values[0])) if single else None
        if parsed is None or operator not in {"equals", "not_equals", "in", "not_in"}:
            return None
        return ("is", parsed if operator in {"equals", "in"} else not parsed)
    if kind == "number":
        numbers = [to_number(value) for value in values]
        if any(number is None for number in numbers):
            return None
        if operator in {"minimum", "maximum"}:
            return (operator, numbers[0]) if single else None
        if operator == "between":
            return ("between", numbers[0], numbers[1]) if len(numbers) == 2 and numbers[0] <= numbers[1] else None
        members = frozenset(numbers)
    else:
        if operator in {"minimum", "maximum", "between"}:
            return None
        members = frozenset(norm_text(value) for value in values)
        if entry.get("allowed") and not members <= {norm_text(value) for value in entry["allowed"]}:
            return None
    return ("in" if operator in {"equals", "in"} else "not_in", members)


def states_scale(document: str, scale: float) -> bool:
    """Is this GPA scale written in the document, for example 70/100 or "thang 4.0"?"""
    number = re.escape(f"{scale:g}").replace(r"\.", "[.,]") + ("(?:[.,]0+)?" if float(scale).is_integer() else "")
    if re.search(rf"(?:/|\bthang(?:\s+điểm)?)\s*{number}(?![.,]?\d|/\d)", document, re.IGNORECASE):
        return True
    return scale == 100 and "%" in document


def tree_problems(extraction: dict) -> str:
    """Name what is wrong with the AND/OR tree, so that it can be repaired."""
    rules, groups = [rule["id"] for rule in extraction["rules"]], [group["id"] for group in extraction["groups"]]
    known, problems = {*rules, *groups}, []
    repeated = sorted({item for item in rules + groups if (rules + groups).count(item) > 1})
    unknown = sorted({member for group in extraction["groups"] for member in group["members"] if member not in known})
    empty = [group["id"] for group in extraction["groups"] if not group["members"]]
    if repeated:
        problems.append("trùng id: " + ", ".join(repeated))
    if unknown:
        problems.append("nhóm tham chiếu id không tồn tại: " + ", ".join(unknown))
    if empty:
        problems.append("nhóm rỗng: " + ", ".join(empty))
    if extraction["root_group"] not in groups:
        problems.append(f"root_group không tồn tại: {extraction['root_group']}")
    return "; ".join(problems) or "các nhóm tham chiếu vòng tròn"


def prepare_extraction(extraction: dict, document: str, catalog: dict) -> dict:
    """Parse one extraction and report problems Python can detect by itself."""
    issues, rules, quotes = [], {}, []
    duplicate = False
    for raw in extraction["rules"]:
        grounded = bool(raw["evidence_quote"].strip()) and raw["evidence_quote"] in document
        quotes.append(grounded)
        if not grounded:
            issues.append({"type": "ungrounded_quote", "rule_id": raw["id"], "detail": raw["evidence_quote"][:200]})
        entry = catalog.get(raw["field"])
        manual = raw["operator"] == "manual"
        condition = canonical_condition(entry, raw["operator"], raw["values"]) if entry and not manual else None
        valid = raw["field"] == "other" and manual or entry is not None and (manual or condition is not None)
        if raw["field"] == "gpa" and not manual:
            scale = raw["gpa_scale"]
            if scale is None:
                # Not an error when the source gives no scale. No student can be compared with it, though.
                valid = valid and not SCALE_IN_QUOTE.search(raw["evidence_quote"])
            elif scale <= 0:
                valid = False
            elif not states_scale(document, scale):
                condition = None
                issues.append({"type": "invented_scale", "rule_id": raw["id"], "detail": f"Tài liệu không nêu thang điểm {scale:g}"})
        if not valid:
            issues.append({"type": "invalid_rule", "rule_id": raw["id"],
                           "detail": f"{raw['field']} {raw['operator']} {raw['values']}"})
        if raw["id"] in rules:
            duplicate = True
        rules[raw["id"]] = {"id": raw["id"], "field": raw["field"], "manual": manual, "condition": condition if valid else None,
                            "gpa_scale": raw["gpa_scale"], "condition_type": raw["condition_type"], "quote": raw["evidence_quote"],
                            "grounded": grounded, "valid": bool(valid)}
    groups = {group["id"]: group for group in extraction["groups"]}
    root = extraction["root_group"]
    mandatory = {key for key, rule in rules.items() if rule["condition_type"] == "mandatory"}
    tree_valid = not duplicate and len(groups) == len(extraction["groups"]) and not groups.keys() & rules.keys()
    used = set()

    def check(node, path):
        if node in path:
            return False
        if node in groups:
            return bool(groups[node]["members"]) and all(check(child, path | {node}) for child in groups[node]["members"])
        used.add(node)
        return node in rules

    if tree_valid and mandatory:
        tree_valid = root in groups and check(root, frozenset())
    if not tree_valid:
        issues.append({"type": "invalid_tree", "rule_id": None, "detail": "Cây điều kiện hỏng: " + tree_problems(extraction)})
    else:
        orphans = sorted(mandatory - used)
        for rule_id in orphans:
            issues.append({"type": "orphan_rule", "rule_id": rule_id, "detail": "Luật bắt buộc không nằm trong cây; được coi là điều kiện AND."})
        if orphans:
            members = ([root] if root in groups else []) + orphans
            groups = {**groups, ROOT_WRAPPER: {"id": ROOT_WRAPPER, "operator": "AND", "members": members}}
            root = ROOT_WRAPPER
    return {"rules": rules, "groups": groups, "root": root, "mandatory": mandatory,
            "tree_valid": tree_valid, "issues": issues, "quotes": quotes}


def hard_issues(extraction: dict, document: str, catalog: dict) -> list[dict]:
    """Definite defects: invented quotes or scales, unusable values, broken trees, rules outside the tree."""
    return prepare_extraction(extraction, document, catalog)["issues"]
