"""Offline checks of the feedback loop with scripted agents. No network."""

import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from openai import OpenAIError

from experiments.compare import cascade_counts, changes
from experiments.refine import (
    CONDITION_CACHE, REVIEW_PROMPTS, SELF_CONDITION_CACHE, Agents, Pacer, audit_condition_checks, build_critic_prompt, build_revise_prompt,
    mode_prompts, number_conditions, read_prompt, refine_extraction, split_critic_issues, unrequested_changes,
)
from experiments.rule_extractor import build_system_prompt
from experiments.rule_schema import load_catalog
from scholarship_extractor.llm import LLMError
from scholarship_extractor.telemetry import RunMetrics

CATALOG = load_catalog()
DOCUMENT = "Tên: Thử nghiệm\nĐiều kiện: Không quá 30 tuổi. Có bằng đại học, hoặc có kinh nghiệm làm việc.\n"
AGE = "Không quá 30 tuổi."
DEGREE = "Có bằng đại học, hoặc có kinh nghiệm làm việc."


def rule(rule_id, field, operator, values, quote):
    return {"id": rule_id, "description": rule_id, "condition_type": "mandatory", "field": field, "operator": operator,
            "values": values, "gpa_scale": None, "evidence_quote": quote}


def extraction(*rules):
    return {"rules": list(rules), "groups": [{"id": "root", "operator": "AND", "members": [item["id"] for item in rules]}], "root_group": "root"}


AGE_RULE = rule("age", "age", "maximum", ["30"], AGE)
DEGREE_RULE = rule("degree", "bachelor_completed", "equals", ["true"], DEGREE)
WORK_RULE = rule("work", "work_experience", "equals", ["true"], DEGREE)
ISSUE = {"issue_type": "missing_condition", "rule_ids": [], "evidence_quote": "hoặc có kinh nghiệm làm việc",
         "explanation": "Thiếu vế thứ hai", "suggestion": "Thêm luật và nhóm OR"}


def condition(number, clause, text, applies_when="", kind="requirement"):
    return {"id": f"C{number}", "clause_number": clause, "kind": kind, "condition": text, "applies_when": applies_when}


CONDITIONS = [condition(1, 1, "Không quá 30 tuổi"), condition(2, 2, "Có bằng đại học"), condition(3, 2, "Có kinh nghiệm làm việc")]


class FakeAgents:
    """revisions: (decision, extraction) pairs; critiques: CriticReport dictionaries."""

    def __init__(self, revisions=(), critiques=(), conditions=None, quote=AGE):
        self.revisions, self.critiques, self.quote = list(revisions), list(critiques), quote
        self.conditions = CONDITIONS if conditions is None else conditions
        self.feedback, self.discussions, self.read_with = [], [], []

    def read_conditions(self, document, metrics, extraction=None):
        self.read_with.append(copy.deepcopy(extraction))
        return self.conditions, {}

    def revise(self, document, current, feedback, metrics):
        self.feedback.append(copy.deepcopy(feedback))
        answer = self.revisions.pop(0)
        if isinstance(answer, Exception):
            raise answer
        decision, revised = answer
        return {"replies": [{"feedback_id": item["id"], "decision": decision, "reason": "lý do", "evidence_quote": self.quote} for item in feedback], "extraction": revised}

    def critique(self, document, current, conditions, discussion, unrequested, metrics):
        self.discussions.append(copy.deepcopy(discussion))
        answer = self.critiques.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def refine(start, mode, agents, max_rounds=2):
    return refine_extraction(DOCUMENT, start, mode=mode, agents=agents, catalog=CATALOG, max_rounds=max_rounds, metrics=None)


def critique(*issues, checks=None, reviews=()):
    checks = {"C1": ["age"], "C2": ["degree"], "C3": ["work"]} if checks is None else checks
    return {"condition_checks": [{"condition_id": key, "rule_ids": ids, "correct": True, "problem": ""} for key, ids in checks.items()],
            "reviews": [{"feedback_id": key, "verdict": verdict, "explanation": "giải thích"} for key, verdict in reviews],
            "issues": list(issues)}


def either_degree_or_work():
    fixed = extraction(AGE_RULE, DEGREE_RULE, WORK_RULE)
    fixed["groups"] = [{"id": "root", "operator": "AND", "members": ["age", "either"]},
                       {"id": "either", "operator": "OR", "members": ["degree", "work"]}]
    return fixed


START = extraction(AGE_RULE, DEGREE_RULE)
HALVES = {"C1": ["age"], "C2": ["degree"], "C3": ["degree"]}


class FeedbackLoopTests(unittest.TestCase):
    def test_clean_extraction_needs_no_call(self):
        result = refine(START, "python", FakeAgents())
        self.assertEqual((result["outcome"], result["discussion"]), ("approved", []))

    def test_unquoted_clause_is_mentioned_once(self):
        agents = FakeAgents([("rejected", extraction({**AGE_RULE, "description": "khác"}))])
        result = refine(extraction(AGE_RULE), "python", agents)
        self.assertEqual([item["detail"] for item in agents.feedback[0]], [DEGREE])
        self.assertEqual((result["outcome"], len(agents.feedback)), ("approved", 1))
        self.assertEqual(result["discussion"][0]["status"], "answered")

    def test_repaired_defect_is_closed_by_python(self):
        broken = extraction({**AGE_RULE, "evidence_quote": "Không có thật"}, DEGREE_RULE)
        result = refine(broken, "python", FakeAgents([("accepted", START)]))
        defect = next(item for item in result["discussion"] if item["type"] == "ungrounded_quote")
        self.assertEqual((result["outcome"], defect["status"]), ("approved", "resolved"))

    def test_critic_issue_is_fixed_and_then_confirmed(self):
        fixed = either_degree_or_work()
        agents = FakeAgents([("accepted", fixed)], [critique(ISSUE), critique(reviews=[("F1", "resolved")])])
        result = refine(START, "critic", agents)
        self.assertEqual((result["outcome"], result["extraction"]), ("approved", fixed))
        self.assertEqual(result["discussion"][0]["status"], "resolved")
        # The second critique sees the first issue together with the Extractor's answer.
        self.assertEqual(agents.discussions[1][0]["replies"][0]["reason"], "lý do")

    def test_critic_reads_the_reason_and_withdraws(self):
        agents = FakeAgents([("rejected", START)], [critique(ISSUE), critique(reviews=[("F1", "resolved")])])
        result = refine(START, "critic", agents)
        self.assertEqual((result["outcome"], result["extraction"]), ("approved", START))
        self.assertEqual(result["discussion"][0]["status"], "withdrawn")

    def test_lasting_disagreement_goes_to_a_person(self):
        agents = FakeAgents([("rejected", START), ("rejected", START)], [critique(ISSUE), critique(reviews=[("F1", "still_open")])])
        result = refine(START, "critic", agents)
        self.assertEqual((result["outcome"], len(agents.feedback)), ("max_rounds", 2))
        self.assertEqual(agents.feedback[1][0]["reviews"][0]["verdict"], "still_open")
        self.assertEqual([item["status"] for item in result["discussion"]], ["needs_human"])

    def test_python_finds_one_rule_used_for_two_halves(self):
        agents = FakeAgents([("accepted", either_degree_or_work())], [critique(checks=HALVES), critique(reviews=[("F1", "resolved")])])
        result = refine(START, "critic", agents)
        self.assertEqual(agents.feedback[0][0]["type"], "one_rule_for_several_conditions")
        self.assertEqual(result["outcome"], "approved")

    def test_resolved_is_not_believed_while_the_table_shows_the_gap(self):
        again = extraction({**AGE_RULE, "description": "khác"}, DEGREE_RULE)
        agents = FakeAgents([("accepted", again), ("accepted", either_degree_or_work())],
                            [critique(checks=HALVES), critique(checks=HALVES, reviews=[("F1", "resolved")])])
        result = refine(START, "critic", agents)
        self.assertEqual(len(agents.feedback), 2)
        self.assertEqual(result["discussion"][0]["status"], "accepted_unverified")

    def test_audit_reports_requirements_only(self):
        conditions = [*CONDITIONS, condition(4, 1, "Ưu tiên người trẻ", kind="selection")]
        report = critique(checks={"C1": [], "C2": ["degree"], "C3": ["work"], "C4": []})
        found = audit_condition_checks(report, either_degree_or_work(), DOCUMENT, CATALOG, conditions)
        self.assertEqual([(item["kind"], item["evidence_quote"]) for item in found], [("condition_without_rule", AGE)])

    def test_problem_written_in_the_table_becomes_feedback(self):
        report = critique()
        report["condition_checks"][0].update(correct=False, problem="Sai ngưỡng tuổi")
        found = audit_condition_checks(report, either_degree_or_work(), DOCUMENT, CATALOG, CONDITIONS)
        self.assertEqual([(item["kind"], item["rule_ids"]) for item in found], [("rule_does_not_match_condition", ["age"])])

    def test_audit_does_not_repeat_a_critic_issue(self):
        self.assertEqual(audit_condition_checks(critique(ISSUE, checks=HALVES), START, DOCUMENT, CATALOG, CONDITIONS), [])

    def test_withdrawal_needs_a_rejection_with_a_real_quote(self):
        agents = FakeAgents([("rejected", START), ("rejected", START)], [critique(ISSUE), critique(reviews=[("F1", "withdrawn")])], quote="bịa")
        result = refine(START, "critic", agents)
        self.assertEqual(result["discussion"][0]["reviews"][0]["overruled"], "withdrawn")
        self.assertEqual(result["discussion"][0]["status"], "needs_human")

    def test_special_case_cannot_be_dropped_by_a_plausible_reason(self):
        conditions = [*CONDITIONS[:2], condition(3, 2, "Có kinh nghiệm làm việc", applies_when="suất dài hạn")]
        checks = {"C1": ["age"], "C2": ["degree"], "C3": []}
        agents = FakeAgents([("rejected", START), ("accepted", either_degree_or_work())],
                            [critique(ISSUE, checks=checks), critique(checks=checks, reviews=[("F1", "withdrawn")])], conditions)
        result = refine(START, "critic", agents)
        self.assertEqual(result["discussion"][0]["reviews"][0]["overruled"], "withdrawn")
        self.assertEqual(result["extraction"], either_degree_or_work())

    def test_claimed_change_without_a_change_is_sent_again(self):
        agents = FakeAgents([("accepted", START), ("accepted", either_degree_or_work())],
                            [critique(ISSUE), critique(reviews=[("F1", "resolved")])])
        result = refine(START, "critic", agents)
        self.assertEqual(result["discussion"][0]["reviews"][0]["overruled"], "resolved")
        self.assertEqual(len(agents.feedback), 2)

    def test_changes_nobody_asked_for_are_listed(self):
        after = extraction({**AGE_RULE, "values": ["35"]}, DEGREE_RULE, WORK_RULE)
        sent = [{"rule_ids": [], "evidence_quote": ISSUE["evidence_quote"], "detail": ""}]
        self.assertEqual(unrequested_changes(START, after, sent), ["age"])

    def test_unchecked_condition_is_not_an_approval(self):
        result = refine(START, "critic", FakeAgents(critiques=[critique(checks={"C1": ["age"]})]))
        self.assertEqual(result["outcome"], "not_fully_reviewed")

    def test_revision_with_new_defects_is_rejected(self):
        broken = extraction({**AGE_RULE, "evidence_quote": "Câu không có trong tài liệu"}, DEGREE_RULE)
        result = refine(START, "critic", FakeAgents([("accepted", broken), ("accepted", broken)], [critique(ISSUE)]))
        self.assertEqual((result["outcome"], result["extraction"]), ("revision_rejected", START))
        self.assertEqual(result["discussion"][0]["status"], "needs_human")

    def test_broken_revision_gets_one_chance_to_be_repaired(self):
        broken = either_degree_or_work()
        broken["groups"][1]["members"].append("ghost")
        agents = FakeAgents([("accepted", broken), ("accepted", either_degree_or_work())], [critique(ISSUE), critique(reviews=[("F1", "resolved")])])
        result = refine(START, "critic", agents)
        self.assertIn("ghost", agents.feedback[1][0]["detail"])
        self.assertEqual((result["outcome"], result["extraction"]), ("approved", either_degree_or_work()))
        self.assertEqual(result["discussion"][0]["status"], "resolved")

    def test_unusable_answer_keeps_the_previous_extraction(self):
        for error in (LLMError("cut off"), OpenAIError("length limit")):
            with self.subTest(error=type(error).__name__):
                result = refine(START, "critic", FakeAgents(critiques=[error]))
                self.assertEqual((result["outcome"], result["extraction"]), ("unusable_answer", START))

    def test_critic_issues_need_a_real_quote_and_a_known_rule(self):
        invented = {**ISSUE, "evidence_quote": "Phải biết tiếng Pháp"}
        unknown = {**ISSUE, "issue_type": "wrong_field", "rule_ids": ["does_not_exist"]}
        kept, dropped = split_critic_issues(critique(ISSUE, invented, unknown), extraction(AGE_RULE), DOCUMENT)
        self.assertEqual((len(kept), len(dropped)), (1, 2))

    def test_self_review_runs_the_same_loop_as_the_critic(self):
        def run(mode):
            agents = FakeAgents([("accepted", either_degree_or_work())], [critique(ISSUE, checks=HALVES), critique(reviews=[("F1", "resolved")])])
            return agents, refine(START, mode, agents)

        critic_agents, critic = run("critic")
        self_agents, own = run("self")
        self.assertEqual((own["outcome"], own["extraction"], own["conditions"]), (critic["outcome"], critic["extraction"], critic["conditions"]))
        self.assertEqual(self_agents.feedback, [[{**item, "source": "self"} for item in critic_agents.feedback[0]]])
        self.assertEqual([item["source"] for item in own["discussion"]], ["self"])
        # Only the Extractor reading its own work is given that work.
        self.assertEqual((critic_agents.read_with, self_agents.read_with), ([None], [START]))

    def test_prompts_do_not_mention_evaluated_scholarships(self):
        prompt = (mode_prompts("critic") + build_critic_prompt()).casefold()
        for name in ("türkiye", "thổ nhĩ kỳ", "eiffel", "twente", "commonwealth", "fulbright", "chalmers", "oxford", "nus", "kth"):
            self.assertNotRegex(prompt, rf"\b{name}\b")


class AgentTests(unittest.TestCase):
    """Check what is sent to each role and what is saved."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.cache, self.sent = Path(temporary.name) / "conditions", []

    def agents(self, answers, run_number=1, mode="critic"):
        agents = Agents(mode=mode, run_number=run_number, client=None, settings=SimpleNamespace(provider="gemini", model="test"),
                        pacer=Pacer(0), max_retries=0, retry_wait=0, cache_dir=self.cache)
        answers = list(answers)
        self.messages = []

        def ask(prompt, payload, schema, metrics, messages=None):
            self.sent.append(copy.deepcopy(payload))
            self.messages.append(copy.deepcopy(messages))
            metrics.begin_call("gemini", "test", "chat/completions").update(status="succeeded", http_status=200, duration_seconds=1.0)
            return schema.model_validate(answers.pop(0)).model_dump(mode="json")

        agents.ask = ask
        return agents

    @staticmethod
    def reading(number, *conditions, kind="requirement"):
        return {"clause_number": number, "kind": kind, "conditions": [{"condition": text, "applies_when": ""} for text in conditions]}

    def test_reader_sees_no_rules_and_rereads_skipped_or_unsplit_clauses(self):
        agents = self.agents([{"clauses": [self.reading(2, DEGREE)]},
                              {"clauses": [self.reading(1, "Không quá 30 tuổi"), self.reading(2, "Có bằng đại học", "Có kinh nghiệm làm việc")]}])
        conditions, notes = agents.read_conditions(DOCUMENT, RunMetrics())
        self.assertEqual([item["condition"] for item in conditions], [item["condition"] for item in CONDITIONS])
        self.assertEqual((notes["skipped_clauses"], notes["unsplit_clauses"], notes["never_read"]), ([1], [2], []))
        self.assertNotIn("extraction", self.sent[0])

    def test_saved_reading_is_reused_and_still_counted_as_cost(self):
        answer = {"clauses": [self.reading(1, "Không quá 30 tuổi"), self.reading(2, "Có bằng đại học", "Có kinh nghiệm làm việc")]}
        first = self.agents([answer]).read_conditions(DOCUMENT, RunMetrics())
        metrics = RunMetrics()
        self.assertEqual(self.agents([]).read_conditions(DOCUMENT, metrics), first)
        self.assertEqual((len(self.sent), len(metrics.calls)), (1, 1))
        self.agents([answer], run_number=2).read_conditions(DOCUMENT, RunMetrics())
        self.assertEqual(len(self.sent), 2)  # Each repetition keeps its own reading.

    def test_critic_is_asked_again_about_conditions_it_forgot(self):
        agents = self.agents([critique(checks={"C1": ["age"]}), critique(checks={"C2": ["degree"], "C3": []})])
        report = agents.critique(DOCUMENT, START, CONDITIONS, [], [], RunMetrics())
        self.assertEqual([item["id"] for item in self.sent[1]["conditions"]], ["C2", "C3"])
        self.assertEqual(len(report["condition_checks"]), 3)
        self.assertNotIn("description", self.sent[0]["extraction"]["rules"][0])
        self.assertIn("description", START["rules"][0])

    def test_separate_critic_starts_a_new_conversation(self):
        agents = self.agents([critique()])
        agents.critique(DOCUMENT, START, CONDITIONS, [], [], RunMetrics())
        roles = [message["role"] for message in self.messages[0]]
        self.assertEqual(roles, ["system", "user"])
        self.assertEqual(self.messages[0][0]["content"], build_critic_prompt())

    def test_self_review_continues_the_extractor_conversation(self):
        answer = {"clauses": [self.reading(1, "Không quá 30 tuổi"), self.reading(2, "Có bằng đại học", "Có kinh nghiệm làm việc")]}
        agents = self.agents([answer, critique()], mode="self")
        agents.read_conditions(DOCUMENT, RunMetrics(), START)
        agents.critique(DOCUMENT, START, CONDITIONS, [], [], RunMetrics())
        for messages, task in zip(self.messages, (read_prompt("self_read_conditions.md"), build_critic_prompt("self"))):
            self.assertEqual([message["role"] for message in messages], ["system", "user", "assistant", "user"])
            self.assertEqual(messages[0]["content"], build_system_prompt())
            self.assertEqual(json.loads(messages[1]["content"]), {"document": DOCUMENT})
            self.assertEqual(json.loads(messages[2]["content"]), START)
            self.assertTrue(messages[3]["content"].startswith(task.rstrip()))
        # The same payload as the Critic gets, so only who reviews differs.
        self.assertEqual(self.sent[1]["conditions"], CONDITIONS)

    def test_self_reading_is_saved_apart_and_depends_on_the_own_answer(self):
        answer = {"clauses": [self.reading(1, "Không quá 30 tuổi"), self.reading(2, "Có bằng đại học", "Có kinh nghiệm làm việc")]}
        self.agents([answer], mode="self").read_conditions(DOCUMENT, RunMetrics(), START)
        self.agents([answer], mode="self").read_conditions(DOCUMENT, RunMetrics(), extraction(AGE_RULE))
        self.agents([], mode="self").read_conditions(DOCUMENT, RunMetrics(), START)
        self.assertEqual(len(self.sent), 2)
        default = Agents(mode="self", run_number=1, client=None, settings=None, pacer=Pacer(0), max_retries=0, retry_wait=0)
        self.assertEqual((default.cache_dir, Agents(mode="critic", run_number=1, client=None, settings=None, pacer=Pacer(0),
                                                    max_retries=0, retry_wait=0).cache_dir), (SELF_CONDITION_CACHE, CONDITION_CACHE))

    def test_self_prompts_change_only_who_reviews(self):
        """Apart from the opening that names the role, the instructions are the Critic's word for word."""
        for critic_name, self_name in zip(REVIEW_PROMPTS["critic"], REVIEW_PROMPTS["self"]):
            critic_lines, self_lines = read_prompt(critic_name).splitlines(), read_prompt(self_name).splitlines()
            different = [(old, new) for old, new in zip(critic_lines, self_lines) if old != new]
            self.assertEqual(len(critic_lines), len(self_lines))
            self.assertLessEqual(len(different), 2, self_name)
            for old, new in different:
                self.assertTrue("critic" in old.casefold() or "trước khi nhìn vào bộ luật" in old, old)
        self.assertNotEqual(mode_prompts("self"), mode_prompts("critic"))

    def test_background_clauses_are_left_out(self):
        self.assertEqual(number_conditions({1: self.reading(1, "Chỉ là thông tin", kind="information")}), [])

    def test_python_mode_keeps_its_original_prompt(self):
        self.assertEqual(mode_prompts("python"), build_revise_prompt())
        self.assertNotIn(read_prompt("revise_with_critic.md"), mode_prompts("python"))


class ComparisonTests(unittest.TestCase):
    def test_correct_feedback_that_was_withdrawn_is_counted(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            item = {"source": "critic", "status": "withdrawn", "evidence_quote": DEGREE, "reviews": [],
                    "replies": [{"decision": "rejected", "grounded": False, "applied": False}]}
            entry = {"source_file": "a.txt", "outcome": "approved", "discussion": [item], "rounds": [{}]}
            (folder / "run_01.json").write_text(json.dumps({"documents": [entry]}), encoding="utf-8")
            error = {"source_file": "a.txt", "type": "missing_rule", "gold_rule_id": "work", "gold_span": "có kinh nghiệm làm việc", "detail": ""}
            report = {"runs": [{"run": 1, "errors": [error], "wrong_pairs": []}]}
            counts = cascade_counts(report, report, folder)
        self.assertEqual(counts["Lỗi lan truyền: điều kiện còn thiếu dù góp ý đúng chỗ đã bị rút lại"], 1)
        self.assertEqual(counts["Lỗi lan truyền: lỗi mới nhưng Critic vẫn duyệt"], 0)
        self.assertEqual(counts["Hời hợt: từ chối không có trích dẫn thật"], 1)

    def test_fixed_and_new_problems_are_counted_separately(self):
        def report(gold_ids, pairs):
            errors = [{"source_file": "a.txt", "type": "missing_rule", "gold_rule_id": item, "detail": ""} for item in gold_ids]
            return {"runs": [{"run": 1, "errors": errors, "wrong_pairs": [{"source_file": "a.txt", "student_id": item} for item in pairs]}]}

        step = changes(report(["x", "y"], ["S1"]), report(["y", "z"], []))
        self.assertEqual((step["errors_fixed"], step["errors_introduced"], step["pairs_fixed"], step["pairs_broken"]), (1, 1, 1, 0))


if __name__ == "__main__":
    unittest.main()
