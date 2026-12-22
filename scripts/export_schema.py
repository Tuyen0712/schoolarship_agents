"""Run after installing the project: python scripts/export_schema.py."""

import json
from pathlib import Path

from scholarship_extractor import Scholarship


def main() -> None:
    destination = Path(__file__).resolve().parents[1] / "schemas" / "scholarship.schema.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(Scholarship.model_json_schema(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(destination)


if __name__ == "__main__":
    main()
