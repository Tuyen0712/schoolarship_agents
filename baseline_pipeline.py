"""Baseline: documents -> one LLM extraction request -> rule engine -> JSON."""

import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import sys
import tempfile
from time import perf_counter

from openai import OpenAI, OpenAIError
from pydantic import Field
from dotenv import load_dotenv

from agents.eligibility_engine import (
    ROOT, ScholarshipPolicy, evaluate_profile_payload, load_json,
)
from scholarship_extractor import Scholarship
from scholarship_extractor.schemas import DocumentModel, NonEmptyText
from scholarship_extractor.llm import LLMError, PROVIDERS, parse_structured, resolve_settings, describe_api_error
from scholarship_extractor.review import REASON_TYPE_LABELS, REVIEW_STAGE_LABELS
from scholarship_extractor.assessment import count_deadline_alert_pairs, count_review_stages
from scholarship_extractor.telemetry import RunMetrics
from scholarship_extractor.checklists import assemble_checklists


class DocumentExtraction(DocumentModel):
    source_file: NonEmptyText
    scholarship: Scholarship


class BatchExtraction(DocumentModel):
    documents: list[DocumentExtraction] = Field(min_length=1)


class BaselineError(ValueError):
    """The baseline input or extraction batch is invalid."""


BATCH_INSTRUCTIONS = """
CHẾ ĐỘ BATCH CHO BASELINE:
Đầu vào là một đối tượng JSON có danh sách documents, mỗi phần tử có
source_file và text. Trích xuất riêng từng tài liệu; không trộn thông tin giữa
các tài liệu. Các quy tắc trích xuất một học bổng bên dưới áp dụng cho đối tượng
scholarship của TỪNG tài liệu, không phải toàn bộ đối tượng JSON đầu ra.
Đầu ra ngoài cùng phải đúng schema BatchExtraction: documents là danh sách
các đối tượng {source_file, scholarship}. Mỗi source_file đầu vào xuất hiện
đúng một lần, giữ nguyên tên file. Không bỏ, thêm hoặc lặp tài liệu.
Không dùng tên file để suy đoán thông tin học bổng. Chỉ dùng nội dung text.
"""


def run_baseline(
    *, client: OpenAI, model: str, source_dir: Path, students_path: Path,
    policies_path: Path, prompt_path: Path, provider: str = "openai", metrics: RunMetrics | None = None,
    as_of: date | None = None,
) -> dict:
    """Preflight locally, make exactly one request without retries, then apply rules."""
    as_of = as_of or date.today()
    metrics = metrics if metrics is not None else RunMetrics()
    preflight_started = perf_counter()
    if not model.strip():
        raise BaselineError("Model ID must not be empty")
    sources = {
        path.name: path.read_text(encoding="utf-8-sig")
        for path in sorted(source_dir.glob("*.txt"))
    }
    if not sources or any(not document.strip() for document in sources.values()):
        raise BaselineError("Source directory must contain nonempty TXT documents")
    students = load_json(students_path)
    policies = [ScholarshipPolicy.model_validate(row) for row in load_json(policies_path)]
    if not isinstance(students, list) or not students:
        raise BaselineError("Student profiles must be a nonempty list")
    student_ids = [row.get("id") if isinstance(row, dict) else None for row in students]
    if any(not isinstance(key, str) or not key.strip() for key in student_ids) or len(set(student_ids)) != len(students):
        raise BaselineError("Student profiles must be nonempty and have unique IDs")
    by_source = {policy.source_file: policy for policy in policies}
    if len(by_source) != len(policies) or set(by_source) != set(sources):
        raise BaselineError("Each TXT document must have exactly one matching source_file policy")
    if len({policy.scholarship_name for policy in policies}) != len(policies):
        raise BaselineError("Scholarship policy names must be unique")
    prompt = prompt_path.read_text(encoding="utf-8-sig")
    if not prompt.strip():
        raise BaselineError("Extraction prompt must not be empty")

    # One batch request, not one request per document. Disable SDK retries too.
    messages = [
            {"role": "system", "content": BATCH_INSTRUCTIONS + "\n" + prompt},
            {"role": "user", "content": json.dumps({"documents": [
                {"source_file": name, "text": text} for name, text in sources.items()
            ]}, ensure_ascii=False)},
        ]
    metrics.stage_seconds["preflight"] = round(perf_counter() - preflight_started, 6)
    extraction_started = perf_counter()
    try:
        batch = parse_structured(client=client, provider=provider, model=model,
                                 messages=messages, schema=BatchExtraction, max_output_tokens=20000, metrics=metrics)
    except LLMError as exc:
        raise BaselineError(str(exc)) from exc
    finally:
        metrics.stage_seconds["extraction"] = round(perf_counter() - extraction_started, 6)
    extracted = {item.source_file: item.scholarship for item in batch.documents}
    if len(extracted) != len(batch.documents) or set(extracted) != set(sources):
        raise BaselineError("LLM omitted, duplicated or invented source_file entries")

    eligibility_started = perf_counter()
    results = [
        evaluate_profile_payload(student, extracted[name], document, by_source[name], as_of)
        for name, document in sources.items()
        for student in students
    ]
    counts = Counter(row["status"] for row in results)
    policy_tasks = assemble_checklists(results)
    metrics.stage_seconds["eligibility"] = round(perf_counter() - eligibility_started, 6)
    measurements = metrics.snapshot("succeeded")
    return {
        "schema_version": "3.1", "pipeline": "baseline", "provider": provider, "model": model,
        "policy_tasks": policy_tasks,
        "llm_calls": measurements["llm_calls"], "metrics": measurements,
        "inputs": {"source_dir": str(source_dir), "students": str(students_path), "policies": str(policies_path)},
        "assumptions": [
            "Chỉ dùng target_degree làm bậc học đích; current_degree là trình độ hiện tại", "Không tự đặt ngưỡng GPA/IELTS",
            "Dùng bộ quy tắc cấu hình sẵn; không gọi LLM để tạo luật hoặc đề xuất",
        ],
        "extractions": [{"source_file": name, "scholarship": extracted[name].model_dump(mode="json")} for name in sources],
        "summary": {
            "students": len(students), "scholarships": len(extracted), "comparisons": len(results),
            **{status: counts[status] for status in ("eligible", "ineligible", "needs_review")},
        },
        "as_of_date": as_of.isoformat(),
        "deadline_alert_pairs": count_deadline_alert_pairs(results),
        "review_breakdown": count_review_stages(results),
        "review_stage_labels": REVIEW_STAGE_LABELS,
        "results": results,
        "reason_type_labels": REASON_TYPE_LABELS,
    }


def save_report(report: dict, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, suffix=".tmp", delete=False) as handle:
            temporary_path = Path(handle.name)
            json.dump(report, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main() -> int:
    # Environment variables override the project-local .env file.
    load_dotenv(ROOT / ".env", override=False)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=ROOT / "dataset")
    parser.add_argument("--students", type=Path, default=ROOT / "dataset/student_profile/students_mock_data.json")
    parser.add_argument("--policies", type=Path, default=ROOT / "data/rules/scholarship_rules.json")
    parser.add_argument("--prompt", type=Path, default=ROOT / "prompts/extract_scholarship.md")
    parser.add_argument("--provider", choices=tuple(PROVIDERS), help="Defaults to LLM_PROVIDER or gemini")
    parser.add_argument("--model", help="Overrides the selected provider's model setting")
    parser.add_argument("--output", type=Path, default=ROOT / "data/processed/baseline_results.json")
    parser.add_argument("--run-log", type=Path, help="Defaults to OUTPUT.run.json; also written on API/validation failure")
    parser.add_argument("--as-of", type=date.fromisoformat, help="YYYY-MM-DD used for past-deadline warnings; defaults to today")
    args = parser.parse_args()
    try:
        settings = resolve_settings(args.provider, args.model)
    except LLMError as exc:
        parser.error(str(exc))
    input_paths = {path.resolve() for path in (args.students, args.policies, args.prompt)}
    run_log = args.run_log or args.output.with_suffix(".run.json")
    if args.output.suffix.lower() != ".json" or args.output.resolve() in input_paths:
        parser.error("Output must be a separate .json file")
    if run_log.suffix.lower() != ".json" or run_log.resolve() in input_paths | {args.output.resolve()}:
        parser.error("Run log must be a separate .json file")
    metrics = RunMetrics()
    try:
        with settings.create_client() as client:
            report = run_baseline(client=client, model=settings.model, provider=settings.provider, source_dir=args.source_dir, students_path=args.students, policies_path=args.policies, prompt_path=args.prompt, metrics=metrics, as_of=args.as_of)
        save_report(report, args.output)
        save_report(report["metrics"], run_log)
    except (OSError, ValueError, OpenAIError) as exc:
        if isinstance(exc, OpenAIError):
            detail = describe_api_error(exc, provider=settings.provider, model=settings.model, api_key=settings.api_key)
        else:
            detail = str(exc) if isinstance(exc, BaselineError) else type(exc).__name__
        print(f"Baseline failed: {detail}", file=sys.stderr)
        try:
            save_report(metrics.snapshot("failed", type(exc).__name__), run_log)
        except OSError:
            print("Could not write the run log.", file=sys.stderr)
        return 1
    print(json.dumps(report["summary"], ensure_ascii=False))
    print(json.dumps({"needs_review": report["review_breakdown"], "as_of_date": report["as_of_date"],
                      "deadline_alert_pairs": report["deadline_alert_pairs"]}, ensure_ascii=False))
    print(f"LLM calls: {report['llm_calls']}. Saved results to {args.output}; run log: {run_log}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
