"""Verify that each evidence quote occurs verbatim in its source document."""

import argparse
import json
from pathlib import Path
import sys

from pydantic import ValidationError

from scholarship_extractor import Scholarship


def verify_quote(evidence_quote: str | None, document: str) -> bool | None:
    """None means no quote to check; do not normalize or fuzzy-match text."""
    if evidence_quote is None:
        return None
    return bool(evidence_quote.strip()) and evidence_quote in document


def verify_scholarship(record: Scholarship, document: str) -> dict:
    """Return a separate report, leaving the extraction schema unchanged."""
    entries = record.model_dump(mode="json")
    eligibility = entries.pop("eligibility")
    entries.update({f"eligibility.{key}": value for key, value in eligibility.items()})
    for index, deadline in enumerate(record.deadlines.value or []):
        entries[f"deadlines.value[{index}]"] = {
            "value": deadline.model_dump(exclude={"evidence_quote"}),
            "evidence_quote": deadline.evidence_quote,
        }
    fields = []
    for field, entry in entries.items():
        verified = verify_quote(entry["evidence_quote"], document)
        fields.append({
            "field": field,
            **entry,
            "verified": verified,
            "status": (
                "not_provided" if verified is None
                else "matched" if verified else "quote_not_found"
            ),
            "action": "reextract_or_manual_review" if verified is False else None,
        })
    return {
        "requires_review": any(field["verified"] is False for field in fields),
        "fields": fields,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Exact original TXT file")
    parser.add_argument("--extraction", type=Path, required=True, help="Extracted JSON object or array")
    parser.add_argument("--record-index", type=int, help="Zero-based index, required for a JSON array")
    parser.add_argument("--output", type=Path, required=True, help="Separate verification report JSON")
    args = parser.parse_args()
    if args.output.resolve() in {args.source.resolve(), args.extraction.resolve()}:
        parser.error("Output must not overwrite source or extraction")
    if args.output.suffix.lower() != ".json":
        parser.error("Output must be a .json file")
    try:
        document = args.source.read_text(encoding="utf-8-sig")
        payload = json.loads(args.extraction.read_text(encoding="utf-8-sig"))
        if isinstance(payload, list):
            index = args.record_index
            if index is None or not 0 <= index < len(payload):
                parser.error("Provide a valid --record-index for the extraction array")
            payload = payload[index]
        elif args.record_index is not None:
            parser.error("--record-index is only used for an extraction array")
        report = verify_scholarship(Scholarship.model_validate(payload), document)
        report.update({
            "source_file": str(args.source.resolve()),
            "extraction_file": str(args.extraction.resolve()),
            "record_index": args.record_index,
        })
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, ValidationError) as exc:
        print(f"Verification failed: {type(exc).__name__}", file=sys.stderr)
        return 2
    print(f"Saved verification report to {args.output}")
    return 1 if report["requires_review"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
