import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from dotenv import load_dotenv
import httpx
from openai import OpenAI, APIStatusError

from agents.eligibility_engine import ROOT
from baseline_pipeline import BatchExtraction, run_baseline
from scholarship_extractor.llm import LLMError, PROVIDERS, parse_structured, resolve_settings


class ProviderSettingsTests(unittest.TestCase):
    def test_gemini_default_model_and_isolated_key(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "gemini-test", "OPENAI_API_KEY": "openai-test", "OPENAI_MODEL": "wrong-model"}, clear=True):
            settings = resolve_settings()
            self.assertEqual(settings.provider, "gemini")
            self.assertEqual(settings.model, "gemini-3.5-flash-lite")
            self.assertEqual(settings.api_key, "gemini-test")
            self.assertNotIn("gemini-test", repr(settings))

    def test_all_providers_select_correct_credentials_and_endpoint(self):
        for name, spec in PROVIDERS.items():
            with self.subTest(provider=name), patch.dict(os.environ, {spec.key_env: "test-key", spec.model_env: "test-model"}, clear=True):
                settings = resolve_settings(name)
                with settings.create_client() as client:
                    self.assertEqual(str(client.base_url).rstrip("/"), spec.base_url.rstrip("/"))
                    self.assertEqual(client.max_retries, 0)
                self.assertEqual(settings.model, "test-model")
                self.assertEqual(settings.api_key, "test-key")

    def test_project_id_is_not_used_as_key(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "gen-lang-client-0417900055"}, clear=True):
            with self.assertRaisesRegex(LLMError, "project ID"):
                resolve_settings()

    def test_project_metadata_does_not_authenticate(self):
        with patch.dict(os.environ, {"GOOGLE_CLOUD_PROJECT": "gen-lang-client-0417900055", "OPENAI_API_KEY": "must-not-fallback"}, clear=True):
            with self.assertRaisesRegex(LLMError, "GEMINI_API_KEY"):
                resolve_settings()

    def test_cli_arguments_override_provider_and_model_environment(self):
        with patch.dict(os.environ, {"LLM_PROVIDER": "gemini", "GROQ_API_KEY": "test", "GROQ_MODEL": "old"}, clear=True):
            settings = resolve_settings("groq", "new")
            self.assertEqual((settings.provider, settings.model), ("groq", "new"))

    def test_dotenv_does_not_override_environment(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"GEMINI_API_KEY": "existing"}, clear=True):
            path = Path(folder) / ".env"
            path.write_text("GEMINI_API_KEY=from-file\nGEMINI_MODEL=gemini-3.5-flash-lite\n", encoding="utf-8")
            load_dotenv(path, override=False)
            self.assertEqual(resolve_settings().api_key, "existing")

    def test_unknown_provider_and_unconfigured_model_rejected(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(LLMError):
                resolve_settings("unknown")
            with self.assertRaisesRegex(LLMError, "MISTRAL_MODEL"):
                resolve_settings("mistral")


class CompatibleProviderTests(unittest.TestCase):
    def setUp(self):
        samples = json.loads((ROOT / "examples/scholarships.json").read_text(encoding="utf-8"))
        self.batch = {"documents": [{"source_file": path.name, "scholarship": sample} for path, sample in zip(sorted((ROOT / "dataset").glob("*.txt")), samples, strict=True)]}
        self.requests = []

    def client(self, provider, *, http_status=200, refusal=False, finish_reason="stop", empty=False):
        def respond(request):
            self.requests.append(request)
            if http_status != 200:
                return httpx.Response(http_status, json={"error": {"message": "Temporary error", "type": "server_error"}})
            return httpx.Response(200, json={
                "id": "chat_test", "object": "chat.completion", "created": 0, "model": "test-model",
                "choices": [] if empty else [{"index": 0, "finish_reason": finish_reason, "message": {
                    "role": "assistant", "content": None if refusal else json.dumps(self.batch),
                    "refusal": "Refused" if refusal else None,
                }}],
            })
        client = OpenAI(api_key="provider-test-key", base_url=PROVIDERS[provider].base_url, max_retries=2, http_client=httpx.Client(transport=httpx.MockTransport(respond)))
        self.addCleanup(client.close)
        return client

    def test_gemini_groq_mistral_one_request_and_308_results(self):
        for provider in ("gemini", "groq", "mistral"):
            with self.subTest(provider=provider):
                before = len(self.requests)
                report = run_baseline(client=self.client(provider), provider=provider, model="test-model", source_dir=ROOT / "dataset", students_path=ROOT / "dataset/student_profile/students_mock_data.json", policies_path=ROOT / "data/rules/scholarship_rules.json", prompt_path=ROOT / "prompts/extract_scholarship.md")
                self.assertEqual(len(self.requests), before + 1)
                self.assertEqual(report["provider"], provider)
                self.assertEqual(report["summary"]["comparisons"], 308)
                request = self.requests[-1]
                self.assertEqual(str(request.url), PROVIDERS[provider].base_url.rstrip("/") + "/chat/completions")
                body = json.loads(request.content)
                self.assertTrue(body["response_format"]["json_schema"]["strict"])
                self.assertNotIn("store", body)
                self.assertEqual(len(json.loads(body["messages"][1]["content"])["documents"]), 11)

    def parse(self, **options):
        return parse_structured(client=self.client("gemini", **options), provider="gemini", model="gemini-3.5-flash-lite", messages=[{"role": "user", "content": "Test"}], schema=BatchExtraction, max_output_tokens=20000)

    def test_compatible_api_errors_are_not_retried(self):
        for status in (429, 503):
            before = len(self.requests)
            with self.subTest(status=status), self.assertRaises(APIStatusError):
                self.parse(http_status=status)
            self.assertEqual(len(self.requests), before + 1)

    def test_refusal_and_empty_choices_rejected(self):
        for options in ({"refusal": True}, {"empty": True}):
            with self.subTest(options=options), self.assertRaises(LLMError):
                self.parse(**options)
