import copy
import json
import unittest

import httpx
from openai import OpenAI

from agents.eligibility_engine import ROOT, StudentProfile
from agents.recommendation_agent import (
    RecommendationError, check_models, recommend_student, render_markdown,
    run_recommendations, score_gaps, validate_recommendations,
)
from scholarship_extractor.recommendations import EligibilityResult, StudentRecommendations


class RecommendationTests(unittest.TestCase):
    def setUp(self):
        self.students_path = ROOT / "dataset/student_profile/students_mock_data.json"
        self.eligibility_path = ROOT / "data/processed/eligibility_results_sample.json"
        self.students = [StudentProfile.model_validate(row) for row in json.loads(self.students_path.read_text(encoding="utf-8"))]
        self.rows = [EligibilityResult.model_validate(row) for row in json.loads(self.eligibility_path.read_text(encoding="utf-8"))["results"]]
        self.student = self.students[0]
        self.results = [row for row in self.rows if row.student_id == self.student.id]
        self.prompt = (ROOT / "prompts/recommend_scholarships.md").read_text(encoding="utf-8")
        self.requests = []

    def sample_output(self, student=None, results=None):
        student = student or self.student
        results = results or self.results
        return {
            "student_id": student.id,
            "recommendations": [{
                "scholarship_name": row.scholarship_name,
                "eligibility_status": row.status,
                "explanation": row.reason,
                "check_explanations": [{"rule_id": check.rule_id, "status": check.status, "explanation": check.reason} for check in row.checks],
                "suggestions": [{"text": "Đối chiếu bậc học muốn ứng tuyển với chương trình.", "based_on_rule_ids": [row.checks[0].rule_id], "profile_fields": ["degree"]}],
            } for row in results],
        }

    def client(self, *, mutation=None, status="completed", refusal=False, empty=False):
        def respond(request):
            body = json.loads(request.content)
            self.requests.append(body)
            data = json.loads(body["input"][1]["content"])
            student = StudentProfile.model_validate(data["student_profile"])
            rows = [EligibilityResult.model_validate(row) for row in data["eligibility_results"]]
            output = self.sample_output(student, rows)
            if mutation:
                mutation(output)
            content = [{"type": "refusal", "refusal": "Refused"}] if refusal else [{"type": "output_text", "text": json.dumps(output), "annotations": []}]
            return httpx.Response(200, json={
                "id": "resp_test", "object": "response", "created_at": 0, "model": "llm-2",
                "status": status, "error": None,
                "incomplete_details": {"reason": "max_output_tokens"} if status == "incomplete" else None,
                "output": [] if empty else [{"id": "msg_test", "type": "message", "role": "assistant", "status": "completed", "content": content}],
            })
        client = OpenAI(api_key="test-only", http_client=httpx.Client(transport=httpx.MockTransport(respond)))
        self.addCleanup(client.close)
        return client

    def recommend(self, **client_options):
        return recommend_student(self.student, self.results, client=self.client(**client_options), model="llm-2", extraction_model="llm-1", system_prompt=self.prompt, assumptions=[])

    def test_ten_students_via_real_sdk_parser(self):
        report = run_recommendations(self.students_path, self.eligibility_path, client=self.client(), model="llm-2", extraction_model="llm-1", system_prompt=self.prompt)
        # One request per student and one recommendation per scholarship, whatever the size of the mock data.
        self.assertEqual(len(report["students"]), len(self.students))
        self.assertEqual(sum(len(row["recommendations"]) for row in report["students"]), len(self.rows))
        self.assertEqual(len(self.requests), len(self.students))
        for request in self.requests:
            self.assertEqual(request["model"], "llm-2")
            self.assertTrue(request["text"]["format"]["strict"])
            data = json.loads(request["input"][1]["content"])
            self.assertTrue(all(row["student_id"] == data["student_profile"]["id"] for row in data["eligibility_results"]))
            # The gaps sent to the model are the ones Python computed, never the model's own arithmetic.
            own = [row for row in self.rows if row.student_id == data["student_profile"]["id"]]
            self.assertEqual(data["score_gaps"], score_gaps(own))
        markdown = render_markdown(report)
        self.assertIn("## KTH Scholarship", markdown)
        self.assertIn("**Gợi ý cá nhân hóa:**", markdown)
        self.assertIn("Cần kiểm tra thêm", markdown)

    def test_single_student_selection(self):
        report = run_recommendations(self.students_path, self.eligibility_path, client=self.client(), model="llm-2", extraction_model="llm-1", system_prompt=self.prompt, student_id="S08")
        self.assertEqual([row["student_id"] for row in report["students"]], ["S08"])
        self.assertEqual(len(self.requests), 1)

    def test_same_model_rejected(self):
        with self.assertRaises(RecommendationError):
            check_models(" same-model ", "same-model")

    def test_altered_decision_rejected(self):
        with self.assertRaisesRegex(RecommendationError, "eligibility decision"):
            self.recommend(mutation=lambda output: output["recommendations"][0].update(eligibility_status="eligible"))

    def test_altered_check_rejected(self):
        with self.assertRaisesRegex(RecommendationError, "check status"):
            self.recommend(mutation=lambda output: output["recommendations"][0]["check_explanations"][1].update(status="pass"))

    def test_missing_scholarship_rejected(self):
        with self.assertRaises(RecommendationError):
            self.recommend(mutation=lambda output: output["recommendations"].pop())

    def test_duplicate_scholarship_rejected(self):
        output = self.sample_output()
        output["recommendations"][1] = copy.deepcopy(output["recommendations"][0])
        with self.assertRaises(RecommendationError):
            validate_recommendations(StudentRecommendations.model_validate(output), self.student, self.results)

    def test_unknown_citation_rejected(self):
        with self.assertRaisesRegex(RecommendationError, "unknown rule"):
            self.recommend(mutation=lambda output: output["recommendations"][0]["suggestions"][0].update(based_on_rule_ids=["made-up"]))

    def test_wrong_student_rejected(self):
        with self.assertRaises(RecommendationError):
            self.recommend(mutation=lambda output: output.update(student_id="S99"))

    def test_stale_profile_rejected_before_api(self):
        self.student.ielts = 6.0
        with self.assertRaisesRegex(RecommendationError, "Profile changed"):
            self.recommend()
        self.assertEqual(self.requests, [])

    def test_refusal_rejected(self):
        with self.assertRaisesRegex(RecommendationError, "refused"):
            self.recommend(refusal=True)

    def test_incomplete_rejected(self):
        with self.assertRaisesRegex(RecommendationError, "not completed"):
            self.recommend(status="incomplete", empty=True)

    def test_no_parsed_output_rejected(self):
        with self.assertRaisesRegex(RecommendationError, "No parsed"):
            self.recommend(empty=True)

    def test_python_calculates_ielts_gap_only_with_known_failed_requirement(self):
        # A scholarship whose IELTS rule is a real requirement; an informational IELTS note never makes a gap.
        result = next(row for row in self.rows if any(item.student_field == "ielts" and item.condition_type == "mandatory" for item in row.checks)).model_copy(deep=True)
        result.status = "ineligible"
        check = next(item for item in result.checks if item.student_field == "ielts" and item.condition_type == "mandatory")
        check.status = "fail"
        check.student_value = 6.0
        check.expected = 7.0
        self.assertEqual(score_gaps([result])[0]["gap"], 1.0)
        check.expected = None
        self.assertEqual(score_gaps([result]), [])
        check.expected = 7.0
        check.student_value = None
        self.assertEqual(score_gaps([result]), [])
        check.student_value = 6.0
        result.status = "needs_review"
        self.assertEqual(score_gaps([result]), [])


if __name__ == "__main__":
    unittest.main()
