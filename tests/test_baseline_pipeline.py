import copy
import json
from pathlib import Path
import tempfile
import unittest

import httpx
from openai import OpenAI, APIStatusError

from agents.eligibility_engine import ROOT
from baseline_pipeline import BaselineError, run_baseline, save_report


class BaselineTests(unittest.TestCase):
    def setUp(self):
        samples = json.loads((ROOT / "examples/scholarships.json").read_text(encoding="utf-8"))
        paths = sorted((ROOT / "dataset").glob("*.txt"))
        self.batch = {"documents": [{"source_file": path.name, "scholarship": sample} for path, sample in zip(paths, samples, strict=True)]}
        self.requests = []

    def client(self, *, batch=None, status="completed", refusal=False, http_status=200, empty=False):
        def respond(request):
            self.requests.append(json.loads(request.content))
            if http_status != 200:
                return httpx.Response(http_status, json={"error": {"message": "Temporary failure", "type": "server_error"}})
            content = [{"type": "refusal", "refusal": "Refused"}] if refusal else [{"type": "output_text", "text": json.dumps(batch or self.batch), "annotations": []}]
            return httpx.Response(200, json={
                "id": "resp_test", "object": "response", "created_at": 0, "model": "test-model",
                "status": status, "error": None,
                "incomplete_details": {"reason": "max_output_tokens"} if status == "incomplete" else None,
                "output": [] if empty else [{"id": "msg_test", "type": "message", "role": "assistant", "status": "completed", "content": content}],
            })
        client = OpenAI(api_key="test-only", max_retries=2, http_client=httpx.Client(transport=httpx.MockTransport(respond)))
        self.addCleanup(client.close)
        return client

    def run_pipeline(self, client, **kwargs):
        return run_baseline(client=client, model="test-model", source_dir=ROOT / "dataset", students_path=ROOT / "dataset/student_profile/students_mock_data.json", policies_path=kwargs.get("policies_path", ROOT / "data/rules/scholarship_rules.json"), prompt_path=ROOT / "prompts/extract_scholarship.md")

    def test_one_llm_request_for_eleven_documents_and_308_results(self):
        report = self.run_pipeline(self.client())
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(report["llm_calls"], 1)
        self.assertEqual(report["summary"], {"students": 28, "scholarships": 11, "comparisons": 308, "eligible": 3, "ineligible": 203, "needs_review": 102})
        payload = json.loads(self.requests[0]["input"][1]["content"])
        self.assertEqual(len(payload["documents"]), 11)
        self.assertNotIn("students", payload)
        self.assertTrue(self.requests[0]["text"]["format"]["strict"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            save_report(report, path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), report)

    def test_no_sdk_retry_on_server_failure(self):
        with self.assertRaises(APIStatusError):
            self.run_pipeline(self.client(http_status=503))
        self.assertEqual(len(self.requests), 1)

    def test_missing_document_rejected(self):
        batch = copy.deepcopy(self.batch)
        batch["documents"].pop()
        with self.assertRaises(BaselineError):
            self.run_pipeline(self.client(batch=batch))

    def test_duplicate_document_rejected(self):
        batch = copy.deepcopy(self.batch)
        batch["documents"][1]["source_file"] = batch["documents"][0]["source_file"]
        with self.assertRaises(BaselineError):
            self.run_pipeline(self.client(batch=batch))

    def test_response_order_does_not_change_source_mapping(self):
        batch = copy.deepcopy(self.batch)
        batch["documents"].reverse()
        report = self.run_pipeline(self.client(batch=batch))
        self.assertEqual(report["summary"]["ineligible"], 203)

    def test_fabricated_quote_becomes_needs_review_without_second_call(self):
        batch = copy.deepcopy(self.batch)
        # study_level backs the degree rule, the most common reason for a failure.
        batch["documents"][0]["scholarship"]["study_level"]["evidence_quote"] = "Fabricated quote"
        report = self.run_pipeline(self.client(batch=batch))
        affected = [row for row in report["results"] if row["source_file"] == batch["documents"][0]["source_file"]]
        self.assertEqual(len(affected), 28)
        self.assertFalse(any(row["status"] == "eligible" for row in affected))
        # No failure may rest on the rule whose evidence was made up.
        degree_rules = {check["rule_id"] for row in affected for check in row["checks"] if check["student_field"] == "target_degree"}
        for row in affected:
            self.assertFalse(degree_rules & set(row["decision"]["supporting_rule_ids"]) and row["status"] == "ineligible")
        self.assertEqual(len(self.requests), 1)

    def test_refusal_and_incomplete_rejected(self):
        for options in ({"refusal": True}, {"status": "incomplete", "empty": True}, {"empty": True}):
            with self.subTest(options=options), self.assertRaises(BaselineError):
                self.run_pipeline(self.client(**options))

    def test_invalid_policies_fail_before_api_call(self):
        with tempfile.TemporaryDirectory() as folder:
            policies = Path(folder) / "policies.json"
            policies.write_text("[]", encoding="utf-8")
            with self.assertRaises(BaselineError):
                self.run_pipeline(self.client(), policies_path=policies)
        self.assertEqual(self.requests, [])


if __name__ == "__main__":
    unittest.main()
