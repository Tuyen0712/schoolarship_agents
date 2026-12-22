"""Offline checks of the final evaluation set. No LLM calls."""

import unittest

from experiments.evaluate import HOLDOUT, gold_decision, load_holdout, read_json, score_run
from experiments.python_checks import hard_issues
from experiments.rule_schema import load_catalog, text_hash

CATALOG = load_catalog()
GOLD, STUDENTS, COMPLEXITY = load_holdout(CATALOG)
ANSWERS = {item["source_file"]: item for item in read_json(HOLDOUT / "answers.json")["scholarships"]}


def document(source):
    return (HOLDOUT / "sources" / source).read_text(encoding="utf-8-sig")


def replay(source):
    item = ANSWERS[source]
    rules = [{"id": rule["id"], "description": "", "condition_type": rule["condition_type"], "field": rule["field"], "operator": rule["operator"],
              "values": rule["values"], "gpa_scale": rule["gpa_scale"], "evidence_quote": rule["evidence_span"]} for rule in item["rules"]]
    return {"rules": rules, "groups": item["groups"], "root_group": item["root_group"]}


def score(extraction, source):
    entry = {"source_file": source, "document_sha256": text_hash(document(source)), "status": "succeeded", "error": None, "extraction": extraction,
             "metrics": {"duration_seconds": 1.0, "llm_calls": 1, "token_totals": {"total_tokens": 1}}}
    return score_run({"run": 1, "documents": [entry]}, GOLD, STUDENTS, CATALOG, HOLDOUT / "sources", COMPLEXITY)


def decision(student_id, source):
    student = next(item for item in STUDENTS if item["profile"].id == student_id)
    return gold_decision(GOLD[source], student, CATALOG)


class HoldoutTests(unittest.TestCase):
    def test_answers_are_valid_and_quote_their_source(self):
        self.assertEqual({path.name for path in (HOLDOUT / "sources").glob("*.txt")}, set(GOLD))
        self.assertEqual(sorted(source for sources in COMPLEXITY.values() for source in sources), sorted(GOLD))
        for source in GOLD:
            with self.subTest(source=source):
                self.assertEqual(hard_issues(replay(source), document(source), CATALOG), [])

    def test_replayed_answers_score_perfectly(self):
        for source in GOLD:
            with self.subTest(source=source):
                result = score(replay(source), source)
                self.assertEqual((result["errors"], result["wrong_pairs"]), ([], []))

    def test_missing_other_rule_does_not_shift_the_remaining_matches(self):
        source = "h4_mext_research.txt"
        extraction = replay(source)
        extraction["rules"] = [rule for rule in extraction["rules"] if rule["id"] != "not_military"]
        extraction["groups"] = [{**group, "members": [item for item in group["members"] if item != "not_military"]} for group in extraction["groups"]]
        self.assertEqual(score(extraction, source)["error_counts"], {"missing_rule": 1})

    def test_expected_decisions(self):
        c, a, k, j, n = (f"{name}.txt" for name in ("h1_chevening", "h2_australia_awards_vn", "h3_gks_graduate", "h4_mext_research", "h5_nzua_vietnam"))
        fails = [("H02", c), ("H10", c), ("H11", c), ("H12", c), ("H15", c), ("H03", a), ("H11", a), ("H17", a), ("H19", a), ("H03", k), ("H05", k), ("H14", k),
                 ("H16", j), ("H25", n), ("H26", n), ("H27", n), ("H28", n), ("H29", n)]
        review = [("H01", c), ("H03", c), ("H13", c), ("H18", a), ("H20", a), ("H04", k), ("H06", k), ("H08", k), ("H09", k), ("H15", k), ("H04", j), ("H07", j),
                  ("H21", j), ("H22", c), ("H23", n), ("H24", n), ("H30", n)]
        for expected, pairs in (("ineligible", fails), ("needs_review", review)):
            for student_id, source in pairs:
                with self.subTest(student=student_id, source=source):
                    self.assertEqual(decision(student_id, source), expected)


if __name__ == "__main__":
    unittest.main()
