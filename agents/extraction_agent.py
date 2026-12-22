"""Read scholarship TXT files, call an LLM, and save validated JSON."""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from openai import OpenAI, OpenAIError
from pydantic import ValidationError

from scholarship_extractor import Scholarship
from agents.verification import verify_scholarship


ROOT = Path(__file__).resolve().parents[1]


class ExtractionError(ValueError):
    """A response cannot be accepted as a scholarship record."""


def check_evidence(record: Scholarship, document: str) -> None:
    """Check literal presence only, not whether the value means the same thing."""
    report = verify_scholarship(record, document)
    failed = [field["field"] for field in report["fields"] if field["verified"] is False]
    if failed:
        raise ExtractionError(
            f"Quote not found in source: {', '.join(failed)}; reextract or review manually"
        )


def extract_scholarship(
    document: str, *, client: OpenAI, model: str, system_prompt: str
) -> Scholarship:
    """Extract one document using the SDK's Pydantic Structured Outputs parser."""
    if not document.strip():
        raise ExtractionError("Document is empty")
    if not system_prompt.strip():
        raise ExtractionError("System prompt is empty")
    response = client.responses.parse(
        model=model,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": document},
        ],
        text_format=Scholarship,
        store=False,
        max_output_tokens=10000,
    )
    if response.status != "completed":
        raise ExtractionError(f"Response not completed: {response.status}")
    for item in response.output:
        if item.type == "message":
            for content in item.content:
                if content.type == "refusal":
                    raise ExtractionError("LLM refused extraction")
    record = response.output_parsed
    if record is None:
        raise ExtractionError("Response has no parsed scholarship")
    check_evidence(record, document)
    return record


def extract_directory(
    input_dir: Path, output_path: Path, *, client: OpenAI, model: str, system_prompt: str
) -> list[Scholarship]:
    """One request per TXT file; publish the batch only if every file succeeds."""
    paths = sorted(input_dir.glob("*.txt"))
    if not paths:
        raise ExtractionError(f"No .txt files found in {input_dir}")
    records = []
    for path in paths:
        print(f"Extracting {path.name}", file=sys.stderr)
        try:
            record = extract_scholarship(
                path.read_text(encoding="utf-8-sig"),
                client=client, model=model, system_prompt=system_prompt,
            )
        except (OpenAIError, ValidationError, ExtractionError, OSError, UnicodeError) as exc:
            # Do not log API response bodies, source documents, or credentials.
            raise ExtractionError(f"{path.name}: extraction failed ({type(exc).__name__})") from exc
        records.append(record)

    payload = json.dumps(
        [record.model_dump(mode="json") for record in records],
        ensure_ascii=False, indent=2,
    ) + "\n"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=output_path.parent, suffix=".tmp", delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(payload)
        temporary_path.replace(output_path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=ROOT / "dataset")
    parser.add_argument("--output", type=Path, default=ROOT / "data/processed/scholarships.json")
    parser.add_argument("--prompt", type=Path, default=ROOT / "prompts/extract_scholarship.md")
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL"))
    args = parser.parse_args()
    if not os.getenv("OPENAI_API_KEY", "").strip():
        parser.error("Set OPENAI_API_KEY in your environment")
    if not args.model or not args.model.strip():
        parser.error("Set OPENAI_MODEL or pass --model with a Structured Outputs model")
    if args.output.suffix.lower() != ".json":
        parser.error("--output must be a .json file")
    try:
        system_prompt = args.prompt.read_text(encoding="utf-8-sig")
        with OpenAI(timeout=120.0, max_retries=2) as client:
            records = extract_directory(
                args.input_dir, args.output, client=client,
                model=args.model, system_prompt=system_prompt,
            )
    except (ExtractionError, OSError, UnicodeError, OpenAIError) as exc:
        message = str(exc) if isinstance(exc, ExtractionError) else type(exc).__name__
        print(f"Error: {message}", file=sys.stderr)
        return 1
    print(f"Saved {len(records)} scholarships to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
