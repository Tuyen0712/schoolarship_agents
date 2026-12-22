import copy
import json
from pathlib import Path
import tempfile
import unittest

import httpx
from openai import OpenAI
from pydantic import ValidationError

from agents.extraction_agent import (
    ExtractionError,
    ROOT,
    extract_directory,
    extract_scholarship,
)
from scholarship_extractor import Scholarship


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.samples = json.loads(
            (ROOT / "examples/scholarships.json").read_text(encoding="utf-8")
        )
        self.sources = [
            p.read_text(encoding="utf-8-sig")
            for p in sorted((ROOT / "dataset").glob("*.txt"))
        ]
        self.prompt = (ROOT / "prompts/extract_scholarship.md").read_text(
            encoding="utf-8"
        )
        self.requests = []

    def client(self, records=None, *, status="completed", refusal=False, empty=False):
        records = records if records is not None else self.samples

        def respond(request):
            index = len(self.requests)
            self.requests.append(json.loads(request.content))
            content = (
                [{"type": "refusal", "refusal": "Refused"}]
                if refusal
                else [
                    {
                        "type": "output_text",
                        "text": json.dumps(records[index]),
                        "annotations": [],
                    }
                ]
            )
            return httpx.Response(
                200,
                json={
                    "id": "resp_test",
                    "object": "response",
                    "created_at": 0,
                    "model": "test-model",
                    "status": status,
                    "error": None,
                    "incomplete_details": (
                        {"reason": "max_output_tokens"}
                        if status == "incomplete"
                        else None
                    ),
                    "output": (
                        []
                        if empty
                        else [
                            {
                                "id": "msg_test",
                                "type": "message",
                                "role": "assistant",
                                "status": "completed",
                                "content": content,
                            }
                        ]
                    ),
                },
            )

        client = OpenAI(
            api_key="test-only",
            http_client=httpx.Client(transport=httpx.MockTransport(respond)),
        )
        self.addCleanup(client.close)
        return client

    def extract(self, client, document=None):
        return extract_scholarship(
            self.sources[0] if document is None else document,
            client=client,
            model="test-model",
            system_prompt=self.prompt,
        )

    def test_ten_files_through_real_sdk_parser(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "results.json"
            records = extract_directory(
                ROOT / "dataset",
                output,
                client=self.client(),
                model="test-model",
                system_prompt=self.prompt,
            )
            self.assertEqual(len(records), 11)
            # Deadline fields added later default to null, so compare with the samples as the schema reads them.
            expected = [Scholarship.model_validate(item).model_dump(mode="json") for item in self.samples]
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), expected)
        for request, source in zip(self.requests, self.sources):
            self.assertEqual(request["input"][0]["content"], self.prompt)
            self.assertEqual(request["input"][1]["content"], source)
            self.assertTrue(request["text"]["format"]["strict"])
            self.assertEqual(request["text"]["format"]["type"], "json_schema")
            self.assertNotIn(
                '"format": "uri"', json.dumps(request["text"]["format"]["schema"])
            )

    def test_fabricated_quote_rejected_and_previous_output_preserved(self):
        samples = copy.deepcopy(self.samples)
        samples[1]["country"]["evidence_quote"] = "This sentence is not in the source."
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "results.json"
            output.write_text("previous result", encoding="utf-8")
            with self.assertRaises(ExtractionError):
                extract_directory(
                    ROOT / "dataset",
                    output,
                    client=self.client(samples),
                    model="test-model",
                    system_prompt=self.prompt,
                )
            self.assertEqual(output.read_text(encoding="utf-8"), "previous result")

    def test_null_pair_accepted(self):
        sample = copy.deepcopy(self.samples[0])
        sample["name"] = {"value": None, "evidence_quote": None}
        self.assertIsNone(self.extract(self.client([sample])).name.value)

    def test_mismatched_null_pair_rejected(self):
        sample = copy.deepcopy(self.samples[0])
        sample["name"]["evidence_quote"] = None
        with self.assertRaises(ValidationError):
            self.extract(self.client([sample]))

    def test_refusal_rejected(self):
        with self.assertRaisesRegex(ExtractionError, "refused"):
            self.extract(self.client(refusal=True))

    def test_incomplete_rejected(self):
        with self.assertRaisesRegex(ExtractionError, "not completed"):
            self.extract(self.client(status="incomplete", empty=True))

    def test_missing_parsed_output_rejected(self):
        with self.assertRaisesRegex(ExtractionError, "no parsed"):
            self.extract(self.client(empty=True))

    def test_empty_document_makes_no_request(self):
        with self.assertRaises(ExtractionError):
            self.extract(self.client(), " ")
        self.assertEqual(self.requests, [])

    def test_semantic_mismatch_is_not_detected_by_quote_check(self):
        sample = copy.deepcopy(self.samples[0])
        sample["country"]["value"] = "Incorrect country"
        self.assertEqual(
            self.extract(self.client([sample])).country.value, "Incorrect country"
        )

    def test_invalid_url_still_rejected_locally(self):
        sample = copy.deepcopy(self.samples[0])
        sample["source_url"]["value"] = "not-a-url"
        with self.assertRaises(ValidationError):
            Scholarship.model_validate(sample)


if __name__ == "__main__":
    unittest.main()
