"""Record or check the exact version of the system used for the final evaluation.

python -m experiments.freeze          compare the files with frozen.json
python -m experiments.freeze --write  record the current files as the frozen version

The second evaluation set has its own record, written once its answers have been reviewed and before
any configuration is run on it:

python -m experiments.freeze --dataset holdout2 --write
python -m experiments.freeze --dataset holdout2
"""

import argparse
import json
import sys
from pathlib import Path

from experiments.rule_schema import HERE, text_hash

RECORD = HERE / "frozen.json"
FILES = ("field_catalog.json", "rule_schema.py", "rule_extractor.py", "python_checks.py", "refine.py", "llm_retry.py", "evaluate.py", "compare.py")


def current() -> dict[str, str]:
    paths = [HERE / name for name in FILES] + sorted((HERE / "prompts").glob("*.md")) + [HERE / "holdout/answers.json"] + sorted((HERE / "holdout/sources").glob("*.txt"))
    return hashes(paths)


def hashes(paths: list[Path]) -> dict[str, str]:
    return {path.relative_to(HERE).as_posix(): text_hash(path.read_text(encoding="utf-8-sig")) for path in paths}


def dataset_files(dataset: str) -> dict[str, str]:
    """Only the answers and documents: the system may change between configurations, the test set may not."""
    folder = HERE / dataset
    return hashes([folder / "answers.json"] + sorted((folder / "sources").glob("*.txt")))


def dataset_record(dataset: str) -> Path:
    return HERE / dataset / "frozen.json"


def changed_files(recorded: dict, found: dict) -> list[str]:
    return sorted(name for name in recorded.keys() | found.keys() if recorded.get(name) != found.get(name))


def require_locked(dataset: str) -> None:
    """Refuse to run on an evaluation set whose answers were not locked, or changed after locking."""
    record = dataset_record(dataset)
    if not record.exists():
        raise ValueError(f"{dataset} chưa được khóa. Rà soát đáp án rồi chạy: python -m experiments.freeze --dataset {dataset} --write")
    changed = changed_files(json.loads(record.read_text(encoding="utf-8")), dataset_files(dataset))
    if changed:
        raise ValueError(f"{dataset} đã thay đổi sau khi khóa: " + ", ".join(changed))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--dataset", choices=("holdout2",), help="lock or check only this evaluation set")
    args = parser.parse_args()
    record, found = (dataset_record(args.dataset), dataset_files(args.dataset)) if args.dataset else (RECORD, current())
    if args.write:
        if args.dataset and record.exists():
            print(f"{args.dataset} đã được khóa từ trước; không ghi đè. Xóa {record} chỉ khi chưa chạy cấu hình nào trên bộ này.")
            return 1
        record.write_text(json.dumps(found, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Đã ghi phiên bản khóa: {record}")
        return 0
    changed = changed_files(json.loads(record.read_text(encoding="utf-8")), found) if record.exists() else ["(chưa khóa)"]
    print("Đúng phiên bản đã khóa." if not changed else "Đã thay đổi sau khi khóa: " + ", ".join(changed))
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
