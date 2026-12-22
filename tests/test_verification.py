import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from agents.verification import verify_quote, verify_scholarship
from scholarship_extractor import Scholarship

ROOT = Path(__file__).resolve().parents[1]


class VerificationTests(unittest.TestCase):
    def test_exact_match_only(self):
        self.assertTrue(verify_quote("IELTS minimum 6.5", "Requirement: IELTS minimum 6.5."))
        self.assertFalse(verify_quote("IELTS minimum 6.5", "IELTS minimum 7.0"))
        self.assertFalse(verify_quote("IELTS minimum 6.5", "ielts minimum 6.5"))
        self.assertFalse(verify_quote("IELTS minimum 6.5", "IELTS  minimum 6.5"))
        self.assertFalse(verify_quote("", "any text"))
        self.assertFalse(verify_quote(" ", "any text"))
        self.assertIsNone(verify_quote(None, "any text"))

    def test_all_ten_samples(self):
        records = json.loads((ROOT / "examples/scholarships.json").read_text(encoding="utf-8"))
        for record, source in zip(records, sorted((ROOT / "dataset").glob("*.txt")), strict=True):
            report = verify_scholarship(Scholarship.model_validate(record), source.read_text(encoding="utf-8-sig"))
            self.assertFalse(report["requires_review"])
            self.assertEqual(len(report["fields"]), 11 + len(record["deadlines"]["value"] or []))
            self.assertTrue(all(field["verified"] is True for field in report["fields"]))

    def test_nested_failure_and_null_are_distinct(self):
        sample = json.loads((ROOT / "examples/scholarships.json").read_text(encoding="utf-8"))[0]
        sample["name"] = {"value": None, "evidence_quote": None}
        sample["eligibility"]["ielts_requirement"] = {"value": "6.5", "evidence_quote": "IELTS minimum 6.5"}
        before = copy.deepcopy(sample)
        source = (ROOT / "dataset/scholarship_1_nus.txt").read_text(encoding="utf-8")
        report = verify_scholarship(Scholarship.model_validate(sample), source)
        fields = {entry["field"]: entry for entry in report["fields"]}
        self.assertTrue(report["requires_review"])
        self.assertFalse(fields["eligibility.ielts_requirement"]["verified"])
        self.assertEqual(fields["eligibility.ielts_requirement"]["action"], "reextract_or_manual_review")
        self.assertIsNone(fields["name"]["verified"])
        self.assertEqual(fields["name"]["status"], "not_provided")
        self.assertEqual(sample, before)

    def test_cli_outputs_report_and_failure_exit_code(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.txt"
            source.write_text("Unrelated document", encoding="utf-8")
            output = Path(folder) / "report.json"
            result = subprocess.run([
                sys.executable, "-m", "agents.verification", "--source", str(source),
                "--extraction", str(ROOT / "examples/scholarships.json"),
                "--record-index", "0", "--output", str(output),
            ], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertTrue(json.loads(output.read_text(encoding="utf-8"))["requires_review"])


if __name__ == "__main__":
    unittest.main()
