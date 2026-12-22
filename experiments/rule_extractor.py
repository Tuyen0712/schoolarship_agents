"""Baseline 1 (single agent): one LLM request per document turns text into rules.

This module must never read data/rules, field_map.json or the student profiles.
"""

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
from time import sleep

from dotenv import load_dotenv
from openai import APIStatusError, OpenAIError

from experiments.llm_retry import GIVE_UP_WAIT, call_with_retry, is_infrastructure_failure, is_transient, suggested_wait
from experiments.rule_schema import HERE, RuleExtraction, catalog_text, load_catalog, text_hash
from scholarship_extractor.llm import LLMError, PROVIDERS, describe_api_error, parse_structured, resolve_settings
from scholarship_extractor.telemetry import RunMetrics, utc_now

ROOT = HERE.parent
PROMPT_PATH = HERE / "prompts" / "extract_rules.md"
DEMO_SOURCE = "scholarship_x11_demo.txt"
CONFIGURATION = "single_agent"
MANIFEST = "manifest.json"
# Stop after this many documents in a row fail even with retries; --resume continues later.
MAX_CONSECUTIVE_OUTAGES = 2


# dev: the 10 scholarships used while tuning. holdout: unseen ones for the final evaluation only.
DATASETS = {"dev": ROOT / "dataset", "holdout": HERE / "holdout" / "sources", "holdout2": HERE / "holdout2" / "sources"}


def folder_suffix(dataset: str) -> str:
    return "" if dataset == "dev" else f"_{dataset}"


def source_folder(manifest: dict) -> Path:
    return DATASETS[manifest.get("dataset", "dev")]


class ProviderUnavailable(RuntimeError):
    """The provider is still overloaded or out of quota after waiting."""


class Pacer:
    """Leave a fixed gap between documents, but not before the first request."""

    def __init__(self, delay: float, sleep_fn=sleep):
        self.delay, self.sleep_fn, self.started = delay, sleep_fn, False

    def wait(self) -> None:
        if self.started and self.delay:
            self.sleep_fn(self.delay)
        self.started = True


def build_system_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8").rstrip() + "\n" + catalog_text(load_catalog()) + "\n"


def extract_rules(document: str, *, client, provider: str, model: str, system_prompt: str, metrics: RunMetrics) -> RuleExtraction:
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": json.dumps({"document": document}, ensure_ascii=False)},
    ]
    return parse_structured(client=client, provider=provider, model=model, messages=messages,
                            schema=RuleExtraction, max_output_tokens=12000, metrics=metrics)


def select_sources(source_dir: Path, names: list[str] | None) -> list[Path]:
    available = {path.name: path for path in sorted(source_dir.glob("*.txt")) if path.name != DEMO_SOURCE}
    if not names:
        return list(available.values())
    unknown = [name for name in names if name not in available]
    if unknown:
        raise ValueError(f"Unknown source files: {', '.join(unknown)}")
    return [path for name, path in available.items() if name in names]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def record_document(path: Path, settings, work) -> tuple[dict, Exception | None]:
    """Run work(document, metrics), which returns the fields to save. Also return the API exception that ended it."""
    document = path.read_text(encoding="utf-8-sig")
    metrics = RunMetrics()
    entry = {"source_file": path.name, "document_sha256": text_hash(document), "status": "failed", "error": None, "extraction": None}
    failure = None
    try:
        entry.update({"status": "succeeded", **work(document, metrics)})
    except OpenAIError as exc:
        failure = exc
        entry["error"] = describe_api_error(exc, provider=settings.provider, model=settings.model, api_key=settings.api_key)
    except ValueError as exc:  # LLMError and malformed structured output are model results, not outages.
        entry["error"] = str(exc) if isinstance(exc, LLMError) else type(exc).__name__
    entry["metrics"] = metrics.snapshot(entry["status"], None if entry["status"] == "succeeded" else "extraction_failed")
    return entry, failure


def process_document(path: Path, *, client, settings, system_prompt: str, max_retries: int, retry_wait: float) -> tuple[dict, Exception | None]:
    def work(document, metrics):
        extraction = call_with_retry(
            lambda: extract_rules(document, client=client, provider=settings.provider, model=settings.model,
                                  system_prompt=system_prompt, metrics=metrics),
            max_retries=max_retries, base_wait=retry_wait)
        return {"extraction": extraction.model_dump(mode="json")}

    return record_document(path, settings, work)


def run_once(run_number: int, sources: list[Path], output_dir: Path, *, client, settings, system_prompt: str, pacer: Pacer,
             max_retries: int, retry_wait: float, configuration: str = CONFIGURATION, process=None) -> dict:
    """Process one repetition. Documents already answered in this folder are kept as they are.

    process(path) replaces the single extraction call in configurations with feedback.
    """
    if process is None:
        def process(path):
            return process_document(path, client=client, settings=settings, system_prompt=system_prompt,
                                    max_retries=max_retries, retry_wait=retry_wait)
    output = output_dir / f"run_{run_number:02d}.json"
    if output.exists():
        report = read_json(output)
    else:
        report = {
            "format_version": "1.1", "configuration": configuration, "run": run_number,
            "provider": settings.provider, "model": settings.model, "started_at": utc_now(),
            "prompt_sha256": text_hash(system_prompt), "documents": [],
        }
    entries = {entry["source_file"]: entry for entry in report["documents"]}
    outages = 0
    for path in sources:
        previous = entries.get(path.name)
        if previous is not None and not is_infrastructure_failure(previous):
            if previous["document_sha256"] != text_hash(path.read_text(encoding="utf-8-sig")):
                raise ValueError(f"{path.name} changed since this folder was created; start a new run instead of --resume")
            continue
        pacer.wait()
        entry, failure = process(path)
        entries[path.name] = entry
        report["documents"] = [entries[item.name] for item in sources if item.name in entries]
        report["finished_at"] = utc_now()
        save_json(output, report)  # Keep finished documents if a later one fails.
        calls = entry["metrics"]["api_calls"]
        seconds = sum(call["duration_seconds"] or 0.0 for call in calls)
        print(f"  [{run_number}] {path.name}: {entry['status']} ({seconds:.1f}s, {len(calls)} lần gọi)"
              + (f" - {entry['error']}" if entry["error"] else ""))
        if failure is None:
            outages = 0
            continue
        if isinstance(failure, APIStatusError) and failure.status_code in {400, 401, 403, 404}:
            raise failure  # Wrong key, model or request: every other document would fail as well.
        if is_transient(failure):
            outages += 1
            if outages >= MAX_CONSECUTIVE_OUTAGES or (suggested_wait(failure) or 0) > GIVE_UP_WAIT:
                raise ProviderUnavailable("Máy chủ vẫn quá tải hoặc đã hết hạn mức sau khi chờ")
    return report


def count_pending(output_dir: Path, runs: int, sources: list[Path]) -> int:
    pending = 0
    for number in range(1, runs + 1):
        path = output_dir / f"run_{number:02d}.json"
        entries = read_json(path)["documents"] if path.exists() else []
        done = {entry["source_file"] for entry in entries if not is_infrastructure_failure(entry)}
        pending += sum(source.name not in done for source in sources)
    return pending


def run_all(run, *, output_dir: Path, runs: int, sources: list[Path], settings, resume_command: str) -> int:
    """Call run(number, client) for every repetition and explain how to continue if it has to stop."""
    pending = count_pending(output_dir, runs, sources)
    print(f"{settings.provider}/{settings.model}: {len(sources)} tài liệu x {runs} lượt; còn {pending} tài liệu cần xử lý")
    try:
        with settings.create_client() as client:
            for number in range(1, runs + 1):
                run(number, client)
    except KeyboardInterrupt:
        print(f"\nĐã dừng. Phần đã xong được giữ lại. Chạy tiếp: {resume_command}", file=sys.stderr)
        return 1
    except ProviderUnavailable as exc:
        print(f"{exc}. Phần đã xong được giữ lại. Chạy tiếp sau: {resume_command}", file=sys.stderr)
        return 1
    except OpenAIError:
        print(f"Dừng vì lỗi cấu hình API ở trên. Sửa xong, chạy tiếp: {resume_command}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"Dừng: {exc}", file=sys.stderr)
        return 1
    remaining = count_pending(output_dir, runs, sources)
    if remaining:
        print(f"Còn {remaining} tài liệu bị lỗi máy chủ. Chạy tiếp: {resume_command}")
        return 1
    print(f"Đủ kết quả, lưu tại {output_dir}")
    print(f"Chấm điểm: python -m experiments.evaluate {output_dir}")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(ROOT / ".env", override=False)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, help="Independent repetitions, default 1; use 3-5 for reported results")
    parser.add_argument("--source", action="append", help="Only this TXT file name; repeatable")
    parser.add_argument("--dataset", choices=tuple(DATASETS), default="dev", help="holdout is for the final evaluation of a frozen system")
    parser.add_argument("--provider", choices=tuple(PROVIDERS))
    parser.add_argument("--model")
    parser.add_argument("--delay", type=float, default=5.0, help="Seconds between documents")
    parser.add_argument("--max-retries", type=int, default=5, help="Extra attempts per document after HTTP 429/503")
    parser.add_argument("--retry-wait", type=float, default=20.0, help="First wait in seconds; doubles each time, up to 180")
    parser.add_argument("--output-dir", type=Path, help="New folder; defaults to experiments/results/<configuration>_<time>")
    parser.add_argument("--resume", type=Path, metavar="FOLDER", help="Finish only missing or 429/503 documents of an earlier folder")
    args = parser.parse_args()
    if args.runs is not None and args.runs < 1 or min(args.delay, args.max_retries, args.retry_wait) < 0:
        parser.error("--runs must be at least 1; --delay, --max-retries and --retry-wait must not be negative")
    if args.resume and (args.source or args.output_dir or args.provider or args.model):
        parser.error("--resume keeps the original documents, provider, model and folder")
    system_prompt = build_system_prompt()
    try:
        if args.resume:
            output_dir = args.resume
            if not (output_dir / MANIFEST).exists():
                raise ValueError(f"{output_dir} has no {MANIFEST}; only folders created by this version can be resumed")
            manifest = read_json(output_dir / MANIFEST)
            if manifest["configuration"] != CONFIGURATION or manifest["prompt_sha256"] != text_hash(system_prompt):
                raise ValueError("The prompt or field catalog changed since this folder was created; start a new run")
            settings = resolve_settings(manifest["provider"], manifest["model"])
            sources = select_sources(source_folder(manifest), manifest["sources"])
            manifest["runs"] = max(manifest["runs"], args.runs or 0)
        else:
            settings = resolve_settings(args.provider, args.model)
            if args.dataset == "holdout2":
                from experiments.freeze import require_locked
                require_locked("holdout2")
            sources = select_sources(DATASETS[args.dataset], args.source)
            if not sources:
                raise ValueError("No source documents found")
            output_dir = args.output_dir or HERE / "results" / f"{CONFIGURATION}{folder_suffix(args.dataset)}_{datetime.now():%Y%m%d_%H%M%S}"
            if output_dir.exists():
                raise ValueError("Output folder already exists; choose a new one or use --resume")
            output_dir.mkdir(parents=True)
            manifest = {"dataset": args.dataset, "configuration": CONFIGURATION, "provider": settings.provider, "model": settings.model,
                        "prompt_sha256": text_hash(system_prompt), "sources": [path.name for path in sources], "runs": args.runs or 1}
        save_json(output_dir / MANIFEST, manifest)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    pacer = Pacer(args.delay)

    def run(number, client):
        run_once(number, sources, output_dir, client=client, settings=settings, system_prompt=system_prompt,
                 pacer=pacer, max_retries=args.max_retries, retry_wait=args.retry_wait)

    return run_all(run, output_dir=output_dir, runs=manifest["runs"], sources=sources, settings=settings,
                   resume_command=f"python -m experiments.rule_extractor --resume {output_dir}")


if __name__ == "__main__":
    raise SystemExit(main())
