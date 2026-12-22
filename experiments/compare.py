"""Compare configurations that were run on the same extractions. Reads gold data; makes no LLM calls."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

from experiments.evaluate import ROOT, ROWS, evaluate_folder, read_json, show


def error_key(run: int, error: dict) -> tuple:
    """Identify one problem across configurations, although rule ids may change after a revision."""
    place = (run, error["source_file"])
    if error["gold_rule_id"]:
        return (*place, "gold", error["gold_rule_id"])
    return (*place, error["type"], re.sub(r"extra:[^,]+", "extra", str(error["detail"])))


def changes(before: dict, after: dict) -> dict:
    """Count problems that disappeared and problems that are new, instead of only the net difference."""
    def errors(report):
        return Counter(error_key(run["run"], item) for run in report["runs"] for item in run["errors"])

    def wrong(report):
        return {(run["run"], item["source_file"], item["student_id"]) for run in report["runs"] for item in run["wrong_pairs"]}

    old, new = errors(before), errors(after)
    fixed, introduced = old - new, new - old
    return {"errors_fixed": sum(fixed.values()), "errors_introduced": sum(introduced.values()),
            "pairs_fixed": len(wrong(before) - wrong(after)), "pairs_broken": len(wrong(after) - wrong(before)),
            "fixed": [list(key) for key in sorted(fixed.elements(), key=str)],
            "introduced": [list(key) for key in sorted(introduced.elements(), key=str)]}


def check_chain(folders: list[Path]) -> None:
    for earlier, later in zip(folders, folders[1:]):
        upstream = read_json(later / "manifest.json").get("upstream")
        if upstream is None or Path(upstream).resolve() != earlier.resolve():
            raise ValueError(f"{later.name} was not started from {earlier.name}; list the folders in the order A B C")


def cascade_counts(before: dict, after: dict, folder: Path) -> dict | None:
    """Did a mistake by one agent pass the other one and reach the final rules?"""
    entries = {(number, entry["source_file"]): entry for number, path in enumerate(sorted(folder.glob("run_*.json")), 1)
               for entry in read_json(path)["documents"] if "discussion" in entry}
    if not any(item["source"] != "python" for entry in entries.values() for item in entry["discussion"]):
        return None
    approved = {key for key, entry in entries.items() if entry["outcome"] == "approved"}
    old = Counter(error_key(run["run"], item) for run in before["runs"] for item in run["errors"])
    new = Counter(error_key(run["run"], item) for run in after["runs"] for item in run["errors"])
    withdrawn = 0
    for run in after["runs"]:
        for error in run["errors"]:
            if error["type"] == "missing_rule":
                entry = entries.get((run["run"], error["source_file"]), {"discussion": []})
                withdrawn += any(item["status"] == "withdrawn" and (error["gold_span"] in item["evidence_quote"] or item["evidence_quote"] in error["gold_span"])
                                 for item in entry["discussion"] if item["evidence_quote"].strip())
    replies = [(item, reply) for entry in entries.values() for item in entry["discussion"] for reply in item["replies"] if item["source"] != "python"]
    rounds = [record for entry in entries.values() for record in entry["rounds"]]
    notes = [entry.get("reading_notes", {}) for entry in entries.values()]
    return {
        "Lỗi lan truyền: lỗi mới nhưng Critic vẫn duyệt": sum(count for key, count in (new - old).items() if key[:2] in approved),
        "Lỗi lan truyền: điều kiện còn thiếu dù góp ý đúng chỗ đã bị rút lại": withdrawn,
        "Lỗi lan truyền: cặp xét sai ở học bổng Critic đã duyệt": sum((run["run"], pair["source_file"]) in approved for run in after["runs"] for pair in run["wrong_pairs"]),
        "Hời hợt: câu Critic bỏ qua khi đọc lần đầu": sum(len(note.get("skipped_clauses", [])) for note in notes),
        "Hời hợt: câu có 'hoặc' phải đọc lại": sum(len(note.get("unsplit_clauses", [])) for note in notes),
        "Hời hợt: điều kiện Critic quên đối chiếu": sum(len(record.get("unchecked_first", [])) for record in rounds),
        "Hời hợt: Extractor không trả lời": sum(reply["decision"] == "no_reply" for _, reply in replies),
        "Hời hợt: từ chối không có trích dẫn thật": sum(reply["decision"] == "rejected" and not reply.get("grounded", True) for _, reply in replies),
        "Hời hợt: nói đã sửa nhưng bộ luật không đổi": sum(reply["decision"] == "accepted" and not reply["applied"] for _, reply in replies),
        "Python không cho Critic đóng góp ý": sum("overruled" in review for entry in entries.values() for item in entry["discussion"] for review in item["reviews"]),
        "Luật bị đổi ngoài góp ý": sum(len(record.get("unrequested_changes", [])) for record in rounds),
    }


def outcomes(folder: Path) -> Counter:
    return Counter(entry["outcome"] for path in sorted(folder.glob("run_*.json"))
                   for entry in read_json(path)["documents"] if "outcome" in entry)


def discussion_rows(folder: Path) -> list[str]:
    """How the agents worked together: who raised feedback, what the Extractor answered, how it ended."""
    items = [item for path in sorted(folder.glob("run_*.json")) for entry in read_json(path)["documents"] for item in entry.get("discussion", [])]
    rows = []
    for source in ("python", "critic", "self", "audit"):
        selected = [item for item in items if item["source"] == source]
        if selected:
            answers = Counter(item["replies"][-1]["decision"] for item in selected if item["replies"])
            status = Counter(item["status"] for item in selected)
            rows.append(f"| {folder.name} | {source} | {len(selected)} | {answers['accepted']} | {answers['rejected']} | {status['resolved']} | "
                        f"{status['withdrawn']} | {status['accepted_unverified']} | {status['needs_human']} |")
    return rows


def render(folders: list[Path], reports: list[dict], steps: list[dict], cascades: list[dict | None]) -> str:
    names = [report["configuration"] for report in reports]
    lines = ["# So sánh cấu hình", "", f"Bộ dữ liệu: {reports[0]['dataset']}. Model: {reports[0]['provider']}/{reports[0]['model']}. Số lượt: {len(reports[0]['runs'])}. "
             "Các cấu hình sau bắt đầu từ chính kết quả của cấu hình trước, nên thời gian, token và số lần gọi là số cộng dồn.", "",
             "| Tiêu chí | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]
    for key, label, percent in ROWS:
        lines.append(f"| {label} | " + " | ".join(show(report["overall"][key], percent) for report in reports) + " |")
    lines += ["", "## Mỗi bước sửa được gì và làm hỏng gì, cộng qua mọi lượt", "",
              "| Bước | Lỗi đã sửa | Lỗi mới | Cặp xét sửa đúng | Cặp xét bị làm sai |", "|---|---|---|---|---|"]
    for before, after, step in zip(names, names[1:], steps):
        lines.append(f"| {before} → {after} | {step['errors_fixed']} | {step['errors_introduced']} | {step['pairs_fixed']} | {step['pairs_broken']} |")
    lines += ["", "## Vòng phản hồi kết thúc thế nào", ""]
    for name, folder in zip(names, folders):
        counts = outcomes(folder)
        if counts:
            lines.append(f"- {name}: " + ", ".join(f"{key} {count}" for key, count in counts.most_common()))
    rows = [row for folder in folders for row in discussion_rows(folder)]
    if rows:
        lines += ["", "## Trao đổi giữa các agent, cộng qua mọi lượt", "",
                  "| Thư mục | Nguồn góp ý | Số góp ý | Extractor đồng ý | Extractor từ chối | Đã xong | Critic rút lại | Đã sửa, chưa kiểm lại | Cần người xem |",
                  "|---" * 9 + "|", *rows, "",
                  "`audit` là mâu thuẫn Python tìm thấy trong bảng đối chiếu của Critic. Nhắc câu chưa trích dẫn (`python`) không có kết luận cuối."]
    for name, cascade in zip(names[1:], cascades):
        if cascade:
            lines += ["", f"## Lỗi lan truyền và trả lời hời hợt: {name}, cộng qua mọi lượt", "", "| Số đo | Số lần |", "|---|---|",
                      *(f"| {label} | {count} |" for label, count in cascade.items())]
    lines += ["", "## Chi tiết", "", "| Bước | Kết quả | Lượt | Tài liệu | Loại | Điều kiện |", "|---|---|---|---|---|---|"]
    for before, after, step in zip(names, names[1:], steps):
        for label, key in (("đã sửa", "fixed"), ("lỗi mới", "introduced")):
            for run, source, kind, detail in step[key]:
                lines.append(f"| {before} → {after} | {label} | {run} | {source} | {'đáp án' if kind == 'gold' else kind} | "
                             + str(detail).replace("|", "/").replace("\n", " ") + " |")
    return "\n".join(lines) + "\n"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+", help="Folders in order: single_agent python_feedback [critic or self_review]")
    args = parser.parse_args()
    if len(args.folders) < 2:
        parser.error("give at least two folders")
    try:
        check_chain(args.folders)
        reports = [evaluate_folder(folder, source_dir=ROOT / "dataset", students_path=ROOT / "dataset/student_profile/students_mock_data.json",
                                   policies_path=ROOT / "data/rules/scholarship_rules.json") for folder in args.folders]
        unfinished = [folder.name for folder, report in zip(args.folders, reports) if not report["complete"]]
        if unfinished:
            raise ValueError(f"Incomplete folders, finish them with --resume first: {', '.join(unfinished)}")
        if len({report["dataset"] for report in reports}) != 1:
            raise ValueError("The folders use different datasets")
        if len({len(report["runs"]) for report in reports}) != 1:
            raise ValueError("The folders do not have the same number of runs")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"Comparison failed: {type(exc).__name__}: {exc}\n")
    steps = [changes(before, after) for before, after in zip(reports, reports[1:])]
    cascades = [cascade_counts(before, after, folder) for before, after, folder in zip(reports, reports[1:], args.folders[1:])]
    markdown = render(args.folders, reports, steps, cascades)
    target = args.folders[-1]
    (target / "comparison.md").write_text(markdown, encoding="utf-8")
    summary = {"folders": [folder.name for folder in args.folders], "overall": {report["configuration"]: report["overall"] for report in reports}, "steps": steps, "cascades": cascades}
    (target / "comparison.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(markdown.split("## Chi tiết")[0])
    print(f"Saved comparison.md and comparison.json to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
