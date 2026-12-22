"""Local schema, quote, numeric, calendar and conservative semantic validation."""

import argparse
import json
from pathlib import Path

from scholarship_extractor.validation import validate_scholarship, validate_student


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=("scholarship", "student"), required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--source", type=Path, help="Original TXT, required for scholarship validation")
    parser.add_argument("--record-index", type=int, help="Required for a JSON array")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.kind == "scholarship" and args.source is None:
        parser.error("--source is required for scholarship validation")
    inputs = {args.input.resolve()} | ({args.source.resolve()} if args.source else set())
    if args.output.suffix.lower() != ".json" or args.output.resolve() in inputs:
        parser.error("Output must be a separate .json file")
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8-sig"))
        if isinstance(payload, list):
            if args.record_index is None or not 0 <= args.record_index < len(payload):
                parser.error("Provide a valid --record-index for arrays")
            payload = payload[args.record_index]
        elif args.record_index is not None:
            parser.error("--record-index only applies to an array")
        if args.kind == "student":
            _, report = validate_student(payload)
        else:
            report = validate_scholarship(payload, args.source.read_text(encoding="utf-8-sig"))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Validation failed: {type(exc).__name__}\n")
    print(f"Saved validation report to {args.output}")
    return 1 if any(item["requires_review"] for item in report["fields"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
