"""Offline checks of the second evaluation set. No LLM calls."""

import unittest

from experiments.evaluate import HOLDOUTS, gold_decision, load_holdout, read_json, score_run
from experiments.python_checks import hard_issues
from experiments.rule_schema import load_catalog, text_hash

FOLDER = HOLDOUTS["holdout2"]
CATALOG = load_catalog()
GOLD, STUDENTS, COMPLEXITY = load_holdout(CATALOG, FOLDER)
ANSWERS = {item["source_file"]: item for item in read_json(FOLDER / "answers.json")["scholarships"]}
SH, ADB, EM = "h6_stipendium_hungaricum.txt", "h7_adb_japan_scholarship.txt", "h8_erasmus_mundus_eimas.txt"


def document(source):
    return (FOLDER / "sources" / source).read_text(encoding="utf-8-sig")


def replay(source):
    item = ANSWERS[source]
    rules = [{"id": rule["id"], "description": "", "condition_type": rule["condition_type"], "field": rule["field"], "operator": rule["operator"],
              "values": rule["values"], "gpa_scale": rule["gpa_scale"], "evidence_quote": rule["evidence_span"]} for rule in item["rules"]]
    return {"rules": rules, "groups": item["groups"], "root_group": item["root_group"]}


def score(extraction, source):
    entry = {"source_file": source, "document_sha256": text_hash(document(source)), "status": "succeeded", "error": None, "extraction": extraction,
             "metrics": {"duration_seconds": 1.0, "llm_calls": 1, "token_totals": {"total_tokens": 1}}}
    return score_run({"run": 1, "documents": [entry]}, GOLD, STUDENTS, CATALOG, FOLDER / "sources", COMPLEXITY)


def decision(student_id, source):
    student = next(item for item in STUDENTS if item["profile"].id == student_id)
    return gold_decision(GOLD[source], student, CATALOG)


class Holdout2Tests(unittest.TestCase):
    def test_answers_are_valid_and_quote_their_source(self):
        self.assertEqual({path.name for path in (FOLDER / "sources").glob("*.txt")}, set(GOLD))
        self.assertEqual(sorted(source for sources in COMPLEXITY.values() for source in sources), sorted(GOLD))
        for source in GOLD:
            with self.subTest(source=source):
                self.assertEqual(hard_issues(replay(source), document(source), CATALOG), [])

    def test_replayed_answers_score_perfectly(self):
        for source in GOLD:
            with self.subTest(source=source):
                result = score(replay(source), source)
                self.assertEqual((result["errors"], result["wrong_pairs"]), ([], []))

    def test_new_set_shares_no_scholarship_with_the_others(self):
        first = read_json(HOLDOUTS["holdout"] / "answers.json")["scholarships"]
        self.assertFalse({item["scholarship_name"] for item in first} & {item["scholarship_name"] for item in ANSWERS.values()})

    def test_expected_decisions(self):
        """Every pair not listed is needs_review: each scholarship has a condition only a person can check."""
        bachelors = [f"H{number}" for number in range(23, 31)] + ["H38"]
        fails = ([("H03", SH), ("H17", SH)]
                 + [(student, ADB) for student in bachelors] + [("H02", ADB), ("H10", ADB), ("H11", ADB), ("H15", ADB), ("H16", ADB), ("H33", ADB)]
                 + [(student, EM) for student in bachelors] + [("H19", EM), ("H20", EM), ("H35", EM)])
        for student in STUDENTS:
            for source in GOLD:
                pair = (student["profile"].id, source)
                with self.subTest(student=pair[0], source=source):
                    self.assertEqual(decision(*pair), "ineligible" if pair in fails else "needs_review")


if __name__ == "__main__":
    unittest.main()
