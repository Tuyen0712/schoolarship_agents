"""Record or check the exact version of the system used for the final evaluation.

python -m experiments.freeze          compare the files with frozen.json
python -m experiments.freeze --write  record the current files as the frozen version
"""

import argparse
import json
import sys

from experiments.rule_schema import HERE, text_hash

RECORD = HERE / "frozen.json"
FILES = ("field_catalog.json", "rule_schema.py", "rule_extractor.py", "python_checks.py", "refine.py", "llm_retry.py", "evaluate.py", "compare.py")


def current() -> dict[str, str]:
    paths = [HERE / name for name in FILES] + sorted((HERE / "prompts").glob("*.md")) + [HERE / "holdout/answers.json"] + sorted((HERE / "holdout/sources").glob("*.txt"))
    return {path.relative_to(HERE).as_posix(): text_hash(path.read_text(encoding="utf-8-sig")) for path in paths}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true")
    if parser.parse_args().write:
        RECORD.write_text(json.dumps(current(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Đã ghi phiên bản khóa: {RECORD}")
        return 0
    recorded, found = json.loads(RECORD.read_text(encoding="utf-8")), current()
    changed = sorted(name for name in recorded.keys() | found.keys() if recorded.get(name) != found.get(name))
    print("Đúng phiên bản đã khóa." if not changed else "Đã thay đổi sau khi khóa: " + ", ".join(changed))
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
