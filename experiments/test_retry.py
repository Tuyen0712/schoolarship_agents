"""Offline checks of waiting, resuming and excluding server failures. No network and no real waiting."""

from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx
from openai import InternalServerError, NotFoundError, RateLimitError

from experiments import rule_extractor
from experiments.llm_retry import call_with_retry, is_infrastructure_failure, suggested_wait
from experiments.rule_schema import RuleExtraction

SETTINGS = SimpleNamespace(provider="gemini", model="test-model", api_key="test-only")


def api_error(kind, status, body=None, headers=None):
    response = httpx.Response(status, headers=headers, request=httpx.Request("POST", "https://example.org"))
    return kind(f"HTTP {status}", response=response, body=body)


def overloaded():
    return api_error(InternalServerError, 503)


class RetryTests(unittest.TestCase):
    def run_calls(self, outcomes, **options):
        outcomes, waits = list(outcomes), []

        def call():
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        settings = {"max_retries": 5, "base_wait": 20} | options
        return call_with_retry(call, sleep_fn=waits.append, log=lambda text: None, **settings), waits

    def test_waits_longer_after_each_503_then_returns_the_answer(self):
        self.assertEqual(self.run_calls([overloaded(), overloaded(), "answer"]), ("answer", [20, 40]))

    def test_429_follows_the_wait_requested_by_the_provider(self):
        error = api_error(RateLimitError, 429, body={"error": {"details": [{"retryDelay": "57s"}]}})
        self.assertEqual(suggested_wait(error), 57)
        self.assertEqual(self.run_calls([error, "answer"]), ("answer", [58]))
        self.assertEqual(suggested_wait(api_error(RateLimitError, 429, headers={"retry-after": "12"})), 12)

    def test_stops_after_the_retry_limit(self):
        with self.assertRaises(InternalServerError):
            self.run_calls([overloaded()] * 3, max_retries=2)

    def test_daily_quota_and_configuration_errors_are_not_retried(self):
        for error in (api_error(RateLimitError, 429, headers={"retry-after": "7200"}), api_error(NotFoundError, 404)):
            with self.subTest(status=error.status_code), self.assertRaises(type(error)):
                self.run_calls([error, "must not be reached"])


class ResumeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.sources = []
        for name in ("a.txt", "b.txt", "c.txt"):
            path = self.folder / name
            path.write_text(f"Tên: {name}\n", encoding="utf-8")
            self.sources.append(path)
        self.output = self.folder / "out"
        self.output.mkdir()
        self.called = []

    def run_once(self, failing=()):
        def fake(document, *, metrics, **unused):
            name = document.split(": ")[1].strip()
            self.called.append(name)
            event = metrics.begin_call("gemini", "test-model", "chat/completions")
            event["duration_seconds"] = 1.0
            if name in failing:
                event.update(status="failed", http_status=503, error_type="InternalServerError")
                raise overloaded()
            event.update(status="succeeded", http_status=200)
            return RuleExtraction(rules=[], groups=[], root_group="root")

        with patch.object(rule_extractor, "extract_rules", fake), patch("builtins.print"):
            return rule_extractor.run_once(1, self.sources, self.output, client=None, settings=SETTINGS, system_prompt="prompt",
                                           pacer=rule_extractor.Pacer(0), max_retries=0, retry_wait=0)

    def test_resume_only_repeats_documents_lost_to_the_server(self):
        first = self.run_once(failing={"b.txt"})
        self.assertEqual([is_infrastructure_failure(entry) for entry in first["documents"]], [False, True, False])
        self.assertEqual(rule_extractor.count_pending(self.output, 1, self.sources), 1)
        self.called.clear()
        second = self.run_once()
        self.assertEqual(self.called, ["b.txt"])
        self.assertEqual([entry["source_file"] for entry in second["documents"]], ["a.txt", "b.txt", "c.txt"])
        self.assertEqual(rule_extractor.count_pending(self.output, 1, self.sources), 0)

    def test_long_outage_stops_instead_of_trying_every_document(self):
        with self.assertRaises(rule_extractor.ProviderUnavailable):
            self.run_once(failing={"a.txt", "b.txt", "c.txt"})
        self.assertEqual(self.called, ["a.txt", "b.txt"])

    def test_changed_document_cannot_be_mixed_into_an_old_run(self):
        self.run_once()
        self.sources[0].write_text("Tên: khác\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.run_once()


if __name__ == "__main__":
    unittest.main()
