"""Read TXT, PDF or a web page into clean numbered lines. No LLM here."""

from html.parser import HTMLParser
import io
import ipaddress
from pathlib import Path
import re
import socket
from urllib.parse import urljoin, urlsplit

import httpx

MAX_BYTES = 20 * 1024 * 1024
MAX_CHARACTERS = 80_000
MIN_CHARACTERS = 200
MAX_REDIRECTS = 5
PASTE_HINT = "Hãy mở trang, chép phần chữ vào một file .txt rồi dùng --file"
BLOCKS = {"p", "div", "section", "article", "main", "header", "h1", "h2", "h3", "h4", "h5", "h6", "li", "ul", "ol", "dl", "dt", "dd",
          "table", "tr", "br", "hr", "blockquote", "pre", "summary", "details", "figcaption"}
SKIPPED = {"script", "style", "noscript", "template", "svg", "nav", "footer", "aside", "button", "select", "iframe"}


BULLET = "• "
BULLET_MARK = re.compile(r"^(?:[•▪◦●‣*]|[-–—](?=\s))\s*")


class IngestError(ValueError):
    """The source cannot be read; the message tells the admin what to do."""


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.all, self.main, self.title = [], [], []
        self.skip, self.skip_depth, self.main_depth, self.in_title = None, 0, 0, False

    def emit(self, text):
        self.all.append(text)
        if self.main_depth:
            self.main.append(text)

    def handle_starttag(self, tag, attrs):
        if self.skip:
            self.skip_depth += tag == self.skip
            return
        if tag in SKIPPED:
            self.skip, self.skip_depth = tag, 1
            return
        self.main_depth += tag == "main"
        self.in_title = self.in_title or tag == "title"
        if tag in BLOCKS:
            self.emit("\n• " if tag == "li" else "\n")
        elif tag in {"td", "th"}:
            self.emit(" | ")

    def handle_startendtag(self, tag, attrs):
        if not self.skip and tag in BLOCKS:
            self.emit("\n")

    def handle_endtag(self, tag):
        if self.skip:
            self.skip_depth -= tag == self.skip
            if not self.skip_depth:
                self.skip = None
            return
        if tag == "title":
            self.in_title = False
        if tag in BLOCKS:
            self.emit("\n")
        if tag == "main" and self.main_depth:
            self.main_depth -= 1

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_title:
            self.title.append(data)
        else:
            # A line break in the HTML source is only a space on the page.
            self.emit(re.sub(r"\s+", " ", data))


def html_to_text(markup: str) -> str:
    parser = TextParser()
    parser.feed(markup)
    parser.close()
    main = "".join(parser.main)
    body = main if len(main.strip()) >= MIN_CHARACTERS else "".join(parser.all)
    return "".join(parser.title).strip() + "\n" + body


def parse_pages(text: str | None, total: int) -> list[int]:
    """"3-5,8" becomes zero-based page numbers."""
    if not text:
        return list(range(total))
    pages = []
    for part in text.split(","):
        match = re.fullmatch(r"\s*(\d+)(?:\s*-\s*(\d+))?\s*", part)
        first, last = (int(match[1]), int(match[2] or match[1])) if match else (0, 0)
        if not 1 <= first <= last <= total:
            raise IngestError(f"--pages không hợp lệ: {part.strip()}. File có {total} trang, ví dụ đúng: 3-5,8")
        pages.extend(range(first - 1, last))
    return sorted(set(pages))


def pdf_to_text(data: bytes, pages: str | None) -> str:
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError as exc:
        raise IngestError("Đọc PDF cần thư viện pypdf: .\\.venv\\Scripts\\python.exe -m pip install pypdf") from exc
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise IngestError("PDF có mật khẩu. " + PASTE_HINT)
        text = "\n".join(reader.pages[number].extract_text() or "" for number in parse_pages(pages, len(reader.pages)))
    except PyPdfError as exc:
        raise IngestError(f"Không đọc được PDF ({type(exc).__name__}). " + PASTE_HINT) from exc
    return join_wrapped_lines(text)


PAGE_MARK = re.compile(r"\s*\bpage\s+\d{1,4}\s*(/|of)\s*\d{1,4}\s*$", re.IGNORECASE)
CONTENTS_LINE = re.compile(r"\.{5,}\s*\d{1,4}\s*$")  # "1.2. Study Levels ........ 5"
# A list mark, a numbered heading, or a footnote ("2 The HUF/EUR exchange rate...") starts a new line.
NEW_ITEM = re.compile(r"^([➢•▪◦●■\-–*]|\(?\d{1,2}(\.\d{1,2})*[.)]\s|\(?[a-z][.)]\s|[IVX]+\.\s|\d{1,2}\s+[A-Z])")
WRAP_WIDTH = 60  # A line this long that stops without punctuation was cut by the page width, not ended.


def join_wrapped_lines(text: str) -> str:
    """PDF lines break in the middle of sentences: join each continuation to its line.

    A continuation starts in lower case, or follows a long line that stopped without punctuation
    ("...Section 39 (1) a) of the Higher" + "Education Act"). A word cut by a hyphen is joined back
    without a space. Page numbers and table-of-contents lines are dropped: a heading in the contents
    would otherwise be read as the scholarship's name.
    """
    joined = []
    for line in (PAGE_MARK.sub("", item).strip() for item in text.splitlines()):
        if not line or re.fullmatch(r"[-–—\s]*\d{1,4}[-–—\s]*", line) or CONTENTS_LINE.search(line):
            continue
        previous = joined[-1] if joined else ""
        open_end = previous and not re.search(r"[.;:!?]$", previous)
        if open_end and re.search(r"\w-$", previous) and line[0].islower():
            joined[-1] += line
        elif open_end and (line[0].islower() or len(previous) >= WRAP_WIDTH and not NEW_ITEM.match(line)):
            joined[-1] += " " + line
        else:
            joined.append(line)
    return "\n".join(joined)


def to_lines(text: str) -> list[str]:
    """Clean spaces, drop repeated lines, and split long paragraphs at sentence ends.

    List items keep one bullet mark, so a heading such as "You are not eligible if you:" can be joined to them later.
    """
    lines, seen, pending = [], set(), False
    for raw in text.replace("\u00a0", " ").replace("\u200b", "").replace("\u00ad", "").splitlines():
        line = re.sub(r"\s+", " ", raw).strip(" |\t")
        mark = BULLET_MARK.match(line)
        line = line[mark.end():].strip(" |") if mark else line
        if not line:
            pending = pending or bool(mark)  # <li><p>text</p></li> puts the mark on its own line.
            continue
        bullet, pending = BULLET if mark or pending else "", False
        if len(line) < 2 or line in seen:
            continue
        seen.add(line)
        parts = re.split(r"(?<=[.;!?])\s+(?=[^\W\d_a-z])", line) if len(line) > 300 else [line]
        lines.extend(bullet + part for part in parts if part)
    return lines


def check_public_address(url: str) -> None:
    """Only public web addresses: a link must not reach this computer or the local network."""
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password:
        raise IngestError("Link phải bắt đầu bằng http:// hoặc https://")
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(parts.hostname, parts.port or 443, type=socket.SOCK_STREAM)}
    except (OSError, UnicodeError, ValueError) as exc:
        raise IngestError(f"Không tìm thấy địa chỉ {parts.hostname}") from exc
    if not addresses or any(not ipaddress.ip_address(address.split("%")[0]).is_global for address in addresses):
        raise IngestError("Link trỏ tới địa chỉ nội bộ, không được phép")


def download(url: str, client: httpx.Client) -> tuple[str, str, bytes, str | None]:
    """Return the final address, content type, body and text encoding."""
    for _ in range(MAX_REDIRECTS + 1):
        check_public_address(url)
        try:
            with client.stream("GET", url) as response:
                if response.is_redirect:
                    url = urljoin(url, response.headers.get("location", ""))
                    continue
                if response.status_code != 200:
                    raise IngestError(f"Trang trả về HTTP {response.status_code}. " + PASTE_HINT)
                body = bytearray()
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) > MAX_BYTES:
                        raise IngestError("File lớn hơn 20 MB")
                return url, response.headers.get("content-type", "").split(";")[0].strip().lower(), bytes(body), response.charset_encoding
        except httpx.HTTPError as exc:
            raise IngestError(f"Không tải được trang ({type(exc).__name__}). " + PASTE_HINT) from exc
    raise IngestError("Trang chuyển hướng quá nhiều lần")


def decode(data: bytes, encoding: str | None = None) -> str:
    if encoding is None:
        declared = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", data[:4096], re.IGNORECASE)
        encoding = declared[1].decode("ascii") if declared else None
    for name in (encoding, "utf-8-sig"):
        if name:
            try:
                return data.decode(name)
            except (LookupError, UnicodeDecodeError):
                pass
    return data.decode("utf-8", errors="replace")


def read_url(url: str, pages: str | None = None, client: httpx.Client | None = None) -> tuple[str, list[str]]:
    headers = {"User-Agent": "ScholarshipCatalog/1.0 (student project; one page per request)", "Accept": "text/html,application/pdf,text/plain"}
    owned = client or httpx.Client(timeout=30.0, follow_redirects=False, headers=headers)
    try:
        final, kind, body, encoding = download(url, owned)
    finally:
        if client is None:
            owned.close()
    if kind == "application/pdf" or body[:5] == b"%PDF-":
        text = pdf_to_text(body, pages)
    elif kind in {"text/html", "application/xhtml+xml", ""}:
        text = html_to_text(decode(body, encoding))
    elif kind == "text/plain":
        text = decode(body, encoding)
    else:
        raise IngestError(f"Chưa hỗ trợ loại file {kind}. " + PASTE_HINT)
    return final, checked_lines(text, "Trang gần như không có chữ, có thể cần JavaScript hoặc đăng nhập. " + PASTE_HINT)


def read_file(path: Path, pages: str | None = None) -> list[str]:
    suffix = path.suffix.lower()
    if suffix not in {".txt", ".md", ".pdf", ".html", ".htm"}:
        raise IngestError("Chỉ nhận .txt, .pdf hoặc .html")
    data = path.read_bytes()
    text = pdf_to_text(data, pages) if suffix == ".pdf" else html_to_text(decode(data)) if suffix in {".html", ".htm"} else decode(data)
    return checked_lines(text, "File gần như không có chữ. PDF dạng ảnh quét chưa được hỗ trợ. " + PASTE_HINT)


def checked_lines(text: str, empty_message: str) -> list[str]:
    lines = to_lines(text)
    size = sum(map(len, lines))
    if size < MIN_CHARACTERS:
        raise IngestError(empty_message)
    if size > MAX_CHARACTERS:
        raise IngestError(f"Văn bản dài {size:,} ký tự, tối đa {MAX_CHARACTERS:,}. Dùng --pages với PDF, hoặc chỉ chép phần điều kiện vào file .txt")
    return lines
