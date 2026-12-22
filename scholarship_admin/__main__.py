"""Add scholarships from a file or a link, review them, and approve them for students.

python -m scholarship_admin add --url https://... --id chevening
python -m scholarship_admin add --file hocbong.pdf --pages 12-16 --id gks --focus "chương trình thạc sĩ"
python -m scholarship_admin show chevening
python -m scholarship_admin approve chevening
"""

import argparse
import getpass
import json
from pathlib import Path
import re
import sys

from dotenv import load_dotenv
from openai import OpenAIError

from scholarship_admin.catalog import Catalog, CatalogError, DEFAULT_FOLDER, ROOT, draft_view, list_view, make_id, now, render_review
from scholarship_admin.ingest import IngestError, read_file, read_url
from scholarship_admin.pipeline import Pipeline, review_points, shown_value
from scholarship_admin.trust import LEVELS, assess_source
from scholarship_extractor.llm import describe_api_error, resolve_settings

# The website shows the message of this exit code to the student: the source itself cannot be read.
SOURCE_ERROR = 3


def add(args, catalog: Catalog) -> None:
    scholarship_id = args.id or make_id(args.file.stem if args.file else args.url.split("://")[-1].rstrip("/"))
    folder = catalog.draft_folder(scholarship_id)
    if (folder / "draft.json").exists() and not args.replace:
        raise CatalogError(f"Đã có bản nháp {scholarship_id}. Thêm --replace để trích lại; bản đã duyệt vẫn giữ cho tới khi duyệt bản mới")
    print("Đọc nguồn...")
    if args.url:
        location, lines = read_url(args.url, args.pages)
    else:
        location, lines = args.source_url or args.file.name, read_file(args.file, args.pages)
    print(f"  {len(lines)} dòng")
    settings = resolve_settings()
    try:
        with settings.create_client() as client:
            result = Pipeline(client=client, settings=settings, delay=args.delay).run(
                lines, url=location if location.startswith("http") else None, focus=args.focus, critic=args.critic, folder=folder)
    except OpenAIError as exc:
        raise CatalogError("Gemini lỗi, chưa lưu gì: " + describe_api_error(exc, provider=settings.provider, model=settings.model, api_key=settings.api_key)) from exc
    result.update(trust=assess_source(location, lines), submitted=args.submitted)
    draft = catalog.save_draft(scholarship_id, result, {"location": location, "retrieved_at": now(), "focus": args.focus, "pages": args.pages}, lines)
    points = review_points(draft)
    print(f"Đã tạo bản nháp {scholarship_id}: {len(draft['extraction']['rules'])} luật, {draft['usage']['llm_calls']} lần gọi Gemini, "
          f"{len(points['errors'])} lỗi cần sửa, {len(points['warnings'])} điểm nên đọc lại")
    print(f"Xem: python -m scholarship_admin show {scholarship_id}\nDuyệt: python -m scholarship_admin approve {scholarship_id}")


def show(args, catalog: Catalog) -> None:
    draft = catalog.load(args.id)
    path = catalog.draft_folder(args.id) / "review.md"
    path.write_text(render_review(draft), encoding="utf-8")
    print(render_review(draft, full=args.full))
    if not args.full:
        print(f"Bản đầy đủ kèm đoạn nguồn: {path}")


def set_fields(args, catalog: Catalog) -> None:
    fields = {key: value.strip() for key, value in (("name", args.name), ("provider", args.provider), ("country", args.country), ("deadlines", args.deadline),
                                                    ("benefits", args.benefits), ("remarks", args.remarks), ("intro", args.intro),
                                                    ("not_covered", args.not_covered), ("steps", args.steps), ("terms", args.terms), ("info_sources", args.info_sources),
                                                    ("level", args.level), ("funding", args.funding),
                                                    ("funding_value", args.funding_value), ("region", args.region), ("code", args.code)) if value and value.strip()}
    if "level" in fields and not set(fields["level"].replace(" ", "").split(",")) <= {"bachelor", "master", "phd"}:
        raise CatalogError("--level chỉ nhận bachelor, master, phd; nhiều bậc thì viết master,phd")
    if "deadlines" in fields and not re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2}", fields["deadlines"]):
        raise CatalogError("--deadline viết dạng 06/10/2026")
    if args.milestone:
        catalog.set_milestones(args.id, args.milestone)
    if not fields and not args.milestone:
        raise CatalogError("Chưa có gì để nhập. Ví dụ: set chevening --name \"Chevening Scholarships\" --country \"Vương quốc Anh\"")
    if fields:
        catalog.set_fields(args.id, fields)
    print("Đã nhập: " + ", ".join([*fields, *(["milestones"] if args.milestone else [])]) + f"\nDuyệt lại để áp dụng: python -m scholarship_admin approve {args.id}")


def change_rule(args, catalog: Catalog) -> None:
    if args.text is not None:
        catalog.set_text(args.id, args.rule_id, args.text)
        print(f"Đã sửa câu chữ: {args.rule_id}\nDuyệt lại để áp dụng: python -m scholarship_admin approve {args.id}")
        return
    catalog.change_rule(args.id, args.rule_id, "manual" if args.manual else "delete")
    print(f"Đã {'chuyển sang người xác nhận' if args.manual else 'xóa'}: {args.rule_id}")


def approve(args, catalog: Catalog) -> None:
    problems = []
    for scholarship_id in args.id:
        try:
            print(f"Đã duyệt {catalog.approve(scholarship_id, approved_by=args.by, accept_warnings=args.accept_warnings, source_checked=args.source_checked)['id']}")
        except CatalogError as exc:
            problems.append(f"{scholarship_id}: {exc}")
    print(f"Danh sách đã duyệt: {catalog.approved_path}")
    if problems:
        raise CatalogError("\n".join(problems))


def reject(args, catalog: Catalog) -> None:
    catalog.reject(args.id, args.reason)
    print(f"Đã từ chối {args.id}. Sinh viên sẽ thấy lý do: {args.reason}")


def withdraw(args, catalog: Catalog) -> None:
    print("Đã gỡ khỏi danh sách cho sinh viên" if catalog.withdraw(args.id) else "Học bổng này chưa từng được duyệt; đã đánh dấu bỏ")


def export(args, catalog: Catalog) -> None:
    """One draft as JSON, for the admin page of the website."""
    print(json.dumps(draft_view(catalog.load(args.id), args.id in {item["id"] for item in catalog.approved()}), ensure_ascii=False))


def show_list(args, catalog: Catalog) -> None:
    approved = {item["id"] for item in catalog.approved()}
    if args.json:
        rows = []
        for path in sorted((catalog.folder / "drafts").glob("*/draft.json")):
            try:
                rows.append(list_view(catalog.load(path.parent.name), path.parent.name in approved))
            except CatalogError as exc:  # One broken draft must not hide the others.
                rows.append({"id": path.parent.name, "status": "broken", "error": str(exc)})
        print(json.dumps(rows, ensure_ascii=False))
        return
    for draft in catalog.drafts():
        name = shown_value(draft, "name") or "chưa có tên"
        origin = f" | SINH VIÊN GỬI, {LEVELS[draft['trust']['level']]}" if draft.get("submitted") and draft.get("trust") else ""
        print(f"{draft['id']}: {name} | bản nháp: {draft['status']} | sinh viên thấy: {'có' if draft['id'] in approved else 'không'}{origin}")
    if not catalog.drafts():
        print("Chưa có học bổng nào")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    load_dotenv(ROOT / ".env", override=False)
    parser = argparse.ArgumentParser(prog="python -m scholarship_admin", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--folder", type=Path, default=DEFAULT_FOLDER, help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("add", help="Trích một học bổng thành bản nháp")
    source = command.add_mutually_exclusive_group(required=True)
    source.add_argument("--url", help="Link trang web hoặc PDF")
    source.add_argument("--file", type=Path, help="File .txt, .pdf hoặc .html")
    command.add_argument("--source-url", help="Link gốc của file, để hiện cho sinh viên")
    command.add_argument("--id", help="Mã ngắn, ví dụ chevening-2027")
    command.add_argument("--pages", help="Chỉ lấy các trang PDF này, ví dụ 12-16")
    command.add_argument("--focus", default="", help="Chương trình cần lấy khi nguồn nói về nhiều chương trình")
    command.add_argument("--critic", choices=("auto", "always", "never"), default="auto", help="auto: chỉ dùng Critic khi điều kiện phức tạp")
    command.add_argument("--replace", action="store_true", help="Trích lại bản nháp đã có")
    command.add_argument("--delay", type=float, default=1.0, help="Số giây nghỉ giữa các lần gọi Gemini")
    command.add_argument("--submitted", action="store_true", help="Do sinh viên gửi từ website; khi duyệt phải thêm --source-checked")
    command.set_defaults(run=add)
    command = commands.add_parser("show", help="Xem luật cạnh đoạn nguồn")
    command.add_argument("id")
    command.add_argument("--full", action="store_true", help="In cả đoạn nguồn")
    command.set_defaults(run=show)
    command = commands.add_parser("set", help="Nhập thông tin mà trang nguồn không có")
    command.add_argument("id")
    for name, text in (("name", "Tên học bổng"), ("provider", "Đơn vị cấp"), ("country", "Quốc gia"), ("deadline", "Hạn nộp"), ("benefits", "Được nhận gì, dạng 'Vé máy bay: một lượt đi và về; Bảo hiểm: ...'"),
                       ("remarks", "Lưu ý cho sinh viên, mỗi ý cách nhau bằng dấu chấm phẩy"), ("intro", "Giới thiệu ngắn: của ai, cho ai, kéo dài bao lâu"),
                       ("not-covered", "Khoản sinh viên phải tự lo, viết như --benefits"), ("steps", "Các bước nộp đơn theo thứ tự, cách nhau bằng dấu chấm phẩy"),
                       ("terms", "Giải thích từ khó, dạng 'UCAS: cổng nộp đơn đại học của Anh; ...'"), ("info-sources", "Link đã dùng để viết phần giới thiệu, cách nhau bằng dấu chấm phẩy")):
        command.add_argument(f"--{name}", help=text)
    command.add_argument("--level", help="Bậc học: bachelor, master, phd; nhiều bậc thì viết master,phd")
    command.add_argument("--funding", choices=("full", "partial"), help="Toàn phần hoặc bán phần")
    command.add_argument("--funding-value", help="Mức tài trợ ngắn, ví dụ '18.000 GBP/năm'")
    command.add_argument("--region", help="Khu vực, ví dụ Châu Âu")
    command.add_argument("--code", help="Mã viết tắt hiện trên website, ví dụ CHEV")
    command.add_argument("--milestone", action="append", help='Mốc phụ, dạng "15/01/2027=Nộp hồ sơ vào trường"; lặp lại được, thay toàn bộ danh sách cũ')
    command.set_defaults(run=set_fields)
    command = commands.add_parser("rule", help="Sửa nhanh một luật sai")
    command.add_argument("id")
    command.add_argument("rule_id")
    choice = command.add_mutually_exclusive_group(required=True)
    choice.add_argument("--manual", action="store_true", help="Không tự xét, để người xác nhận")
    choice.add_argument("--delete", action="store_true", help="Xóa khỏi bộ luật")
    choice.add_argument("--text", help="Sửa câu hiện cho sinh viên, không đổi điều kiện được kiểm tra")
    command.set_defaults(run=change_rule)
    command = commands.add_parser("approve", help="Duyệt để sinh viên thấy")
    command.add_argument("id", nargs="+", help="Một hoặc nhiều mã")
    command.add_argument("--by", default=getpass.getuser(), help="Người duyệt")
    command.add_argument("--accept-warnings", action="store_true", help="Đã đọc các điểm cần xem và đồng ý")
    command.add_argument("--source-checked", action="store_true", help="Đã tự kiểm tra đơn vị cấp có thật (bắt buộc với học bổng sinh viên gửi)")
    command.set_defaults(run=approve)
    command = commands.add_parser("reject", help="Từ chối học bổng sinh viên gửi")
    command.add_argument("id")
    command.add_argument("--reason", required=True, help="Lý do, sinh viên sẽ đọc được")
    command.set_defaults(run=reject)
    command = commands.add_parser("withdraw", help="Gỡ khỏi danh sách cho sinh viên")
    command.add_argument("id")
    command.set_defaults(run=withdraw)
    command = commands.add_parser("list", help="Liệt kê bản nháp và trạng thái")
    command.add_argument("--json", action="store_true", help="In dạng JSON cho trang quản trị của website")
    command.set_defaults(run=show_list)
    command = commands.add_parser("export", help="In một bản nháp dạng JSON cho trang quản trị của website")
    command.add_argument("id")
    command.set_defaults(run=export)
    args = parser.parse_args(argv)
    try:
        args.run(args, Catalog(args.folder))
    except IngestError as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return SOURCE_ERROR
    except (CatalogError, ValueError, OSError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
