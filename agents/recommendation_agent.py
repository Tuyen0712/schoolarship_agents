"""LLM 2 explains eligibility decisions and proposes personalized next steps."""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from openai import OpenAI, OpenAIError

from agents.eligibility_engine import ROOT, StudentProfile, load_json
from scholarship_extractor.rules import student_value
from scholarship_extractor.checklists import hydrate_policy_tasks
from scholarship_extractor.recommendations import EligibilityResult, StudentRecommendations


class RecommendationError(ValueError):
    """The recommendation does not match its authoritative engine input."""


def check_models(model: str, extraction_model: str) -> None:
    if not model.strip() or not extraction_model.strip():
        raise RecommendationError("Configure both recommendation and extraction model IDs")
    if model.strip() == extraction_model.strip():
        raise RecommendationError("LLM 2 must use a different model ID from Extraction Agent")


def score_gaps(results: list[EligibilityResult]) -> list[dict]:
    gaps = []
    for result in results:
        # A needs_review result may have failed verification, so do not assert a gap.
        if result.status != "ineligible":
            continue
        for check in result.checks:
            if (
                check.student_field == "ielts" and check.status == "fail"
                and check.condition_type in {None, "mandatory"}
                and isinstance(check.student_value, (int, float))
                and isinstance(check.expected, (int, float))
                and 0 <= check.student_value < check.expected <= 9
            ):
                gaps.append({
                    "scholarship_name": result.scholarship_name, "rule_id": check.rule_id,
                    "field": "ielts", "current": check.student_value,
                    "required": check.expected, "gap": round(check.expected - check.student_value, 4),
                })
    return gaps


def validate_inputs(student: StudentProfile, results: list[EligibilityResult]) -> None:
    if not results or len({row.scholarship_name for row in results}) != len(results):
        raise RecommendationError("Missing or duplicate scholarship results")
    for row in results:
        if not row.checks:
            raise RecommendationError("Repair the schema-invalid profile and rerun eligibility before requesting recommendations")
        if row.student_id != student.id or row.student_name != student.name:
            raise RecommendationError("Eligibility results belong to another student")
        for check in row.checks:
            if check.student_field and check.student_value != student_value(student, check.student_field):
                raise RecommendationError("Profile changed since eligibility evaluation; rerun engine")


def validate_recommendations(output: StudentRecommendations, student: StudentProfile, results: list[EligibilityResult]) -> None:
    expected = {row.scholarship_name: row for row in results}
    names = [item.scholarship_name for item in output.recommendations]
    if output.student_id != student.id or len(names) != len(set(names)) or set(names) != set(expected):
        raise RecommendationError("LLM changed student ID or scholarship coverage")
    for item in output.recommendations:
        row = expected[item.scholarship_name]
        if item.eligibility_status != row.status:
            raise RecommendationError("LLM changed the eligibility decision")
        checks = {check.rule_id: check for check in row.checks}
        ids = [check.rule_id for check in item.check_explanations]
        if len(ids) != len(set(ids)) or set(ids) != set(checks):
            raise RecommendationError("LLM omitted, duplicated or invented a rule")
        for check in item.check_explanations:
            if check.status != checks[check.rule_id].status:
                raise RecommendationError("LLM changed a check status")
        for suggestion in item.suggestions:
            if not set(suggestion.based_on_rule_ids).issubset(checks):
                raise RecommendationError("Suggestion cites an unknown rule")


def recommend_student(
    student: StudentProfile, results: list[EligibilityResult], *, client: OpenAI,
    model: str, extraction_model: str, system_prompt: str, assumptions: list[str],
) -> StudentRecommendations:
    check_models(model, extraction_model)
    validate_inputs(student, results)
    if not system_prompt.strip():
        raise RecommendationError("System prompt is empty")
    response = client.responses.parse(
        model=model,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps({
                "student_profile": student.model_dump(),
                "eligibility_results": [row.model_dump() for row in results],
                "score_gaps": score_gaps(results), "assumptions": assumptions,
            }, ensure_ascii=False)},
        ],
        text_format=StudentRecommendations, store=False, max_output_tokens=16000,
    )
    if response.status != "completed":
        raise RecommendationError(f"Response not completed: {response.status}")
    for item in response.output:
        if item.type == "message" and any(content.type == "refusal" for content in item.content):
            raise RecommendationError("LLM refused recommendations")
    if response.output_parsed is None:
        raise RecommendationError("No parsed recommendations")
    validate_recommendations(response.output_parsed, student, results)
    return response.output_parsed


def render_markdown(report: dict) -> str:
    labels = {"eligible": "Đáp ứng điều kiện đã kiểm tra", "ineligible": "Chưa đủ điều kiện", "needs_review": "Cần kiểm tra thêm"}
    lines = ["# Gợi ý học bổng", "", f"Model LLM 2: {report['model']}", ""]
    for student in report["students"]:
        lines += [f"# {student['student_name']} ({student['student_id']})", ""]
        for item in student["recommendations"]:
            lines += [f"## {item['scholarship_name']}", "", f"**Kết quả Eligibility Engine:** {labels[item['eligibility_status']]}", "", f"**Giải thích:** {item['explanation']}", "", "**Các điều kiện đã đối chiếu:**", ""]
            for check in item["check_explanations"]:
                lines.append(f"- `{check['rule_id']}` ({check['status']}): {check['explanation']}")
            lines += ["", "**Gợi ý cá nhân hóa:**", ""]
            lines += [f"- {suggestion['text']}" for suggestion in item["suggestions"]]
            for gap in student["score_gaps"]:
                if gap["scholarship_name"] == item["scholarship_name"]:
                    lines += ["", f"**Khoảng thiếu IELTS (Python tính):** {gap['current']:g} → {gap['required']:g}; cần thêm {gap['gap']:g} điểm."]
            lines.append("")
    return "\n".join(lines)


def run_recommendations(students_path: Path, eligibility_path: Path, *, client: OpenAI, model: str, extraction_model: str, system_prompt: str, student_id: str | None = None) -> dict:
    check_models(model, extraction_model)
    students = [StudentProfile.model_validate(item) for item in load_json(students_path)]
    if not students or len({student.id for student in students}) != len(students):
        raise RecommendationError("Missing students or duplicate student IDs")
    data = load_json(eligibility_path)
    rows = [EligibilityResult.model_validate(hydrate_policy_tasks(row, data.get("policy_tasks", []))) for row in data["results"]]
    if any(row.student_id not in {student.id for student in students} for row in rows):
        raise RecommendationError("Eligibility report contains unknown students")
    selected = [student for student in students if student_id is None or student.id == student_id]
    if not selected:
        raise RecommendationError("Requested student ID was not found")
    batches = [(student, [row for row in rows if row.student_id == student.id]) for student in selected]
    for student, results in batches:
        validate_inputs(student, results)
    report = {
        "model": model, "extraction_model": extraction_model,
        "inputs": {"students": str(students_path), "eligibility": str(eligibility_path)},
        "limitations": "Kiểm tra cấu trúc, ID và trạng thái không chứng minh mọi lời giải thích của LLM đúng ngữ nghĩa.",
        "students": [],
    }
    for student, results in batches:
        print(f"Recommending for {student.id}", file=sys.stderr)
        output = recommend_student(student, results, client=client, model=model, extraction_model=extraction_model, system_prompt=system_prompt, assumptions=data.get("assumptions", []))
        report["students"].append({**output.model_dump(mode="json"), "student_name": student.name, "score_gaps": score_gaps(results)})
    return report


def write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False, suffix=".tmp") as handle:
            temporary_path = Path(handle.name)
            handle.write(text)
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--students", type=Path, default=ROOT / "dataset/student_profile/students_mock_data.json")
    parser.add_argument("--eligibility", type=Path, default=ROOT / "data/processed/eligibility_results.json")
    parser.add_argument("--prompt", type=Path, default=ROOT / "prompts/recommend_scholarships.md")
    parser.add_argument("--output", type=Path, default=ROOT / "data/processed/recommendations.json")
    parser.add_argument("--markdown", type=Path, default=ROOT / "data/processed/recommendations.md")
    parser.add_argument("--student-id")
    parser.add_argument("--model", default=os.getenv("RECOMMENDATION_MODEL"))
    parser.add_argument("--extraction-model", default=os.getenv("OPENAI_MODEL"))
    args = parser.parse_args()
    if not os.getenv("OPENAI_API_KEY", "").strip():
        parser.error("Set OPENAI_API_KEY")
    if not args.model or not args.extraction_model:
        parser.error("Set RECOMMENDATION_MODEL and OPENAI_MODEL or pass both model arguments")
    inputs = {path.resolve() for path in (args.students, args.eligibility, args.prompt)}
    if args.output.resolve() in inputs or args.markdown.resolve() in inputs or args.output.resolve() == args.markdown.resolve():
        parser.error("Outputs must be separate from each other and from inputs")
    if args.output.suffix.lower() != ".json" or args.markdown.suffix.lower() != ".md":
        parser.error("Use .json and .md output files")
    try:
        check_models(args.model, args.extraction_model)
        with OpenAI(timeout=180.0, max_retries=2) as client:
            report = run_recommendations(args.students, args.eligibility, client=client, model=args.model, extraction_model=args.extraction_model, system_prompt=args.prompt.read_text(encoding="utf-8-sig"), student_id=args.student_id)
        write_file(args.output, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        write_file(args.markdown, render_markdown(report))
    except (ValueError, OSError, OpenAIError, KeyError, TypeError) as exc:
        message = str(exc) if isinstance(exc, RecommendationError) else type(exc).__name__
        print(f"Recommendation failed: {message}", file=sys.stderr)
        return 1
    print(f"Saved {len(report['students'])} student reports to {args.output} and {args.markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
