"""Offline checks of the scorer itself. No LLM calls: gold rules are replayed as a fake extraction."""

import copy
import json
import unittest

from experiments.evaluate import (
    ROOT, canonical_condition, load_gold, load_students, read_json, score_run, usage,
)
from experiments.python_checks import hard_issues
from experiments.rule_extractor import build_system_prompt
from experiments.rule_schema import HERE, RuleExtraction, load_catalog, text_hash

CATALOG = load_catalog()
FIELD_MAP = read_json(HERE / "field_map.json")
GOLD = load_gold(read_json(ROOT / "data/rules/scholarship_rules.json"), FIELD_MAP, CATALOG)
STUDENTS = load_students(read_json(ROOT / "dataset/student_profile/students_mock_data.json"))
SOURCES = ROOT / "dataset"
COMMONWEALTH = "scholarship_8_commonwealth.txt"


def show_number(value):
    return str(int(value)) if float(value).is_integer() else str(value)


def replay(source):
    """Express gold rules in the extractor's output format."""
    document = (SOURCES / source).read_text(encoding="utf-8-sig")
    quote = document.splitlines()[0]
    rules = []
    for rule in GOLD[source]["rules"].values():
        operator, values = "manual", []
        if rule["condition"]:
            kind, *parts = rule["condition"]
            if kind == "is":
                operator, values = "equals", [str(parts[0]).lower()]
            elif kind in {"in", "not_in"}:
                operator = kind
                values = [show_number(item) if isinstance(item, float) else item for item in sorted(parts[0])]
            else:
                operator, values = kind, [show_number(item) for item in parts]
        rules.append({"id": rule["id"], "description": rule["id"], "condition_type": "mandatory", "field": rule["field"],
                      "operator": operator, "values": values, "gpa_scale": rule["gpa_scale"], "evidence_quote": quote})
    known = {rule["id"] for rule in rules}
    groups = [{"id": group["id"], "operator": group["operator"], "members": list(group["members"])} for group in GOLD[source]["groups"].values()]
    # Deadline rules are scored separately, so remove their now empty group.
    for group in groups:
        group["members"] = [item for item in group["members"] if item in known or item in GOLD[source]["groups"] and item != "submission_conditions"]
    groups = [group for group in groups if group["members"]]
    return {"rules": rules, "groups": groups, "root_group": GOLD[source]["root"]}


def make_run(extractions):
    documents = []
    for source, extraction in extractions.items():
        document = (SOURCES / source).read_text(encoding="utf-8-sig")
        documents.append({
            "source_file": source, "document_sha256": text_hash(document), "error": None if extraction else "simulated",
            "status": "succeeded" if extraction else "failed", "extraction": extraction,
            "metrics": {"duration_seconds": 1.0, "llm_calls": 1, "token_totals": {"total_tokens": 10}},
        })
    return {"run": 1, "documents": documents}


def score(extractions):
    return score_run(make_run(extractions), GOLD, STUDENTS, CATALOG, SOURCES, FIELD_MAP["complexity"])


def group(extraction, group_id):
    return next(item for item in extraction["groups"] if item["id"] == group_id)


class ScorerTests(unittest.TestCase):
    def test_replayed_gold_scores_perfectly(self):
        extractions = {source: RuleExtraction.model_validate(replay(source)).model_dump(mode="json") for source in GOLD}
        result = score(extractions)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["wrong_pairs"], [])
        for key in ("evidence_grounding", "rule_completeness", "rule_precision", "rule_f1", "logic_accuracy",
                    "eligibility_accuracy", "unknown_recall"):
            self.assertEqual(result["overall"][key], 1.0, key)
        self.assertEqual(result["overall"]["false_eligible"], 0)

    def test_or_read_as_and_is_a_semantic_error_that_changes_decisions(self):
        extraction = replay(COMMONWEALTH)
        group(extraction, "degree_options")["operator"] = "AND"
        result = score({COMMONWEALTH: extraction})
        self.assertEqual(result["overall"]["rule_completeness"], 1.0)
        self.assertEqual(result["overall"]["logic_accuracy"], 0.5)
        self.assertEqual(result["python_detectable_errors"], 0)
        self.assertEqual(result["error_counts"], {"wrong_logic": 1})
        wrong = {pair["student_id"]: pair["predicted"] for pair in result["wrong_pairs"]}
        self.assertEqual(wrong.get("S15"), "ineligible")
        self.assertEqual(wrong.get("S17"), "ineligible")

    def test_missing_rule_lowers_completeness_not_precision(self):
        extraction = replay(COMMONWEALTH)
        extraction["rules"] = [rule for rule in extraction["rules"] if rule["id"] != "relevant_postgraduate"]
        group(extraction, "lower_second_path")["members"].remove("relevant_postgraduate")
        result = score({COMMONWEALTH: extraction})
        self.assertLess(result["overall"]["rule_completeness"], 1.0)
        self.assertEqual(result["overall"]["rule_precision"], 1.0)
        self.assertEqual(result["error_counts"]["missing_rule"], 1)
        # S16 has a 2:2 degree without the required postgraduate qualification.
        self.assertIn("S16", {pair["student_id"] for pair in result["wrong_pairs"]})

    def test_invented_rule_lowers_precision(self):
        extraction = replay(COMMONWEALTH)
        extraction["rules"].append({**extraction["rules"][0], "id": "invented", "field": "age", "operator": "maximum", "values": ["30"]})
        group(extraction, "application_conditions")["members"].append("invented")
        result = score({COMMONWEALTH: extraction})
        self.assertEqual(result["overall"]["rule_completeness"], 1.0)
        self.assertLess(result["overall"]["rule_precision"], 1.0)
        self.assertEqual(result["error_counts"], {"extra_rule": 1})

    def test_python_detectable_problems_are_separated(self):
        extraction = replay("scholarship_9_fulbright_vn.txt")
        extraction["rules"][0]["evidence_quote"] = "Câu này không có trong tài liệu"
        extraction["rules"][1]["field"] = "not_in_catalog"
        result = score({"scholarship_9_fulbright_vn.txt": extraction})
        self.assertEqual(result["error_counts"]["ungrounded_quote"], 1)
        self.assertEqual(result["error_counts"]["invalid_rule"], 1)

    def test_broken_tree_never_produces_a_decision(self):
        extraction = replay(COMMONWEALTH)
        group(extraction, "degree_options")["members"].append("does_not_exist")
        result = score({COMMONWEALTH: extraction})
        self.assertEqual(result["error_counts"]["invalid_tree"], 1)
        self.assertTrue(all(pair["predicted"] == "needs_review" for pair in result["wrong_pairs"]))

    def test_failed_document_counts_as_missing_everything(self):
        result = score({COMMONWEALTH: None})
        self.assertEqual(result["overall"]["rule_completeness"], 0.0)
        self.assertEqual(result["overall"]["failed_documents"], 1)

    def test_server_failure_is_excluded_instead_of_scored_as_zero(self):
        run = make_run({COMMONWEALTH: replay(COMMONWEALTH), "scholarship_2_kth.txt": None})
        refused = {"status": "failed", "http_status": 503, "error_type": "InternalServerError", "duration_seconds": 0.2,
                   "tokens": {"total_tokens": None}}
        run["documents"][1]["metrics"]["api_calls"] = [refused]
        result = score_run(run, GOLD, STUDENTS, CATALOG, SOURCES, FIELD_MAP["complexity"])
        self.assertEqual(result["overall"]["rule_completeness"], 1.0)
        self.assertEqual([item["source_file"] for item in result["excluded"]], ["scholarship_2_kth.txt"])
        answered = {**refused, "status": "succeeded", "http_status": 200, "duration_seconds": 4.0, "tokens": {"total_tokens": 900}}
        run["documents"][0]["metrics"]["api_calls"] = [refused, answered]
        overall = score_run(run, GOLD, STUDENTS, CATALOG, SOURCES, FIELD_MAP["complexity"])["overall"]
        self.assertEqual((overall["llm_calls"], overall["total_tokens"], overall["server_retries"]), (1, 900, 1))
        self.assertEqual(overall["seconds_per_document"], 4.0)

    def test_unparseable_answer_is_still_a_model_failure(self):
        run = make_run({COMMONWEALTH: None})
        run["documents"][0]["metrics"]["api_calls"] = [{"status": "failed", "http_status": 200, "error_type": "LLMError",
                                                        "duration_seconds": 3.0, "tokens": {"total_tokens": 500}}]
        result = score_run(run, GOLD, STUDENTS, CATALOG, SOURCES, FIELD_MAP["complexity"])
        self.assertEqual(result["overall"]["failed_documents"], 1)

    def test_split_exclusions_equal_one_exclusion_list(self):
        source = "scholarship_9_fulbright_vn.txt"
        extraction = replay(source)
        rule = next(item for item in extraction["rules"] if item["id"] == "field_exclusion")
        values, rule["values"] = rule["values"], rule["values"][:1]
        for number, value in enumerate(values[1:]):
            extraction["rules"].append({**rule, "id": f"split_{number}", "operator": "not_equals", "values": [value]})
            group(extraction, "application_conditions")["members"].append(f"split_{number}")
        result = score({source: extraction})
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["overall"]["rule_precision"], 1.0)

    def test_separate_minimum_and_maximum_equal_a_range(self):
        source = "scholarship_3_sisgp.txt"
        extraction = replay(source)
        rule = next(item for item in extraction["rules"] if item["id"] == "duration")
        rule.update(operator="minimum", values=["1"])
        extraction["rules"].append({**rule, "id": "duration_max", "operator": "maximum", "values": ["2"]})
        group(extraction, "application_conditions")["members"].append("duration_max")
        self.assertEqual(score({source: extraction})["errors"], [])

    def test_exclusions_joined_by_or_are_not_merged(self):
        source = "scholarship_9_fulbright_vn.txt"
        extraction = replay(source)
        rule = next(item for item in extraction["rules"] if item["id"] == "field_exclusion")
        values, rule["values"] = rule["values"], rule["values"][:1]
        extraction["rules"].append({**rule, "id": "rest", "values": values[1:]})
        members = group(extraction, "application_conditions")["members"]
        members[members.index("field_exclusion")] = "wrong_or"
        extraction["groups"].append({"id": "wrong_or", "operator": "OR", "members": ["field_exclusion", "rest"]})
        self.assertGreater(len(score({source: extraction})["errors"]), 0)

    def test_unquoted_clause_is_found_by_python_but_a_half_read_clause_is_not(self):
        source = "scholarship_x10_eiffel.txt"
        document = (SOURCES / source).read_text(encoding="utf-8-sig")
        extraction = replay(source)
        for rule in extraction["rules"]:
            rule["evidence_quote"] = GOLD[source]["rules"][rule["id"]]["evidence"][1]
        self.assertTrue(all(rule["evidence_quote"] in document for rule in extraction["rules"]))
        dropped = {"short_award", "long_award", "not_enrolled_in_france"}
        extraction["rules"] = [rule for rule in extraction["rules"] if rule["id"] not in dropped]
        extraction["groups"] = [item for item in extraction["groups"] if item["id"] not in {"duration_options", "long_award_path"}]
        group(extraction, "application_conditions")["members"].remove("duration_options")
        missing = [item for item in score({source: extraction})["errors"] if item["type"] == "missing_rule"]
        self.assertEqual(len(missing), 3)
        self.assertTrue(all(item["python_can_flag"] for item in missing))

        source = "scholarship_6_turkiye.txt"
        extraction = replay(source)
        sentence = "Đã tốt nghiệp bậc học trước, hoặc sẽ tốt nghiệp trước tháng 8 của năm học hiện tại."
        for rule in extraction["rules"]:
            rule["evidence_quote"] = sentence if rule["id"] == "already_graduated" else GOLD[source]["rules"][rule["id"]]["evidence"][1]
        extraction["rules"] = [rule for rule in extraction["rules"] if rule["id"] != "graduating_before_august"]
        group(extraction, "graduation_options")["members"].remove("graduating_before_august")
        missing = [item for item in score({source: extraction})["errors"] if item["type"] == "missing_rule"]
        self.assertEqual([item["python_can_flag"] for item in missing], [False])

    def test_concrete_range_for_an_unclear_condition_is_an_error(self):
        source = "scholarship_7_twente.txt"
        extraction = replay(source)
        rule = next(item for item in extraction["rules"] if item["id"] == "class_rank")
        rule.update(operator="between", values=["5", "10"])
        result = score({source: extraction})
        self.assertEqual(result["error_counts"], {"over_interpretation": 1})
        self.assertLess(result["overall"]["rule_completeness"], 1.0)

    def test_invented_gpa_scale_is_found_but_an_unstated_scale_may_be_null(self):
        document = "Để gia hạn cần GPA tối thiểu 3,50 hoặc tương đương. Nộp trước 01/5/2027."
        rule = {"id": "r1", "description": "", "condition_type": "renewal", "field": "gpa", "operator": "minimum",
                "values": ["3.50"], "gpa_scale": 5.0, "evidence_quote": "GPA tối thiểu 3,50"}
        extraction = {"rules": [rule], "groups": [], "root_group": "root"}
        self.assertEqual([item["type"] for item in hard_issues(extraction, document, CATALOG)], ["invented_scale"])
        rule["gpa_scale"] = None
        self.assertEqual(hard_issues(extraction, document, CATALOG), [])
        rule.update(evidence_quote="GPA 3.5/5.0")
        self.assertEqual([item["type"] for item in hard_issues(extraction, "Cần GPA 3.5/5.0", CATALOG)], ["invalid_rule"])
        rule["gpa_scale"] = 5.0
        self.assertEqual(hard_issues(extraction, "Cần GPA 3.5/5.0", CATALOG), [])

    def test_cost_of_earlier_configurations_is_included(self):
        call = {"status": "succeeded", "http_status": 200, "duration_seconds": 2.0, "tokens": {"total_tokens": 100}}
        entry = {"metrics": {"api_calls": []}, "metrics_history": [{"api_calls": [call]}, {"api_calls": [call]}]}
        self.assertEqual(usage(entry), {"seconds": 4.0, "llm_calls": 2, "total_tokens": 200, "server_retries": 0})

    def test_equivalent_ways_to_write_a_condition(self):
        flag, number = CATALOG["full_time"], CATALOG["ielts"]
        self.assertEqual(canonical_condition(flag, "equals", ["false"]), canonical_condition(flag, "not_equals", ["true"]))
        self.assertEqual(canonical_condition(number, "minimum", ["6.5"]), canonical_condition(number, "minimum", ["6,5"]))
        self.assertIsNone(canonical_condition(number, "minimum", ["6.5 điểm"]))
        self.assertIsNone(canonical_condition(CATALOG["target_degree"], "equals", ["college"]))

    def test_scoring_does_not_change_the_extraction(self):
        extraction = replay(COMMONWEALTH)
        before = copy.deepcopy(extraction)
        score({COMMONWEALTH: extraction})
        self.assertEqual(extraction, before)

    def test_prompt_does_not_reveal_gold_names(self):
        prompt = build_system_prompt()
        for source, names in FIELD_MAP["scoped"].items():
            for student_field in names.values():
                self.assertNotIn(student_field, prompt)
        self.assertNotIn("scholarship_rules", prompt)
        self.assertNotIn(json.dumps("gold"), prompt)


if __name__ == "__main__":
    unittest.main()
