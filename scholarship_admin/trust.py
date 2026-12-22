"""Signals that help the admin decide whether a source is trustworthy. Rules only, no LLM.

This never approves or rejects by itself: a clean result does not prove that a scholarship is real.
"""

import re
from urllib.parse import urlsplit

OFFICIAL = re.compile(r"(^|\.)(gov|gob|gouv|go|gc|govt|edu|ac|mil)(\.[a-z]{2})$|(^|\.)(gov|edu|int|mil)$|(^|\.)europa\.eu$")
KNOWN = ("daad.de", "chevening.org", "campusfrance.org", "studyinkorea.go.kr", "studyinsweden.se", "si.se", "fulbright.org", "britishcouncil.org",
         "turkiyeburslari.gov.tr", "erasmus-plus.ec.europa.eu", "utwente.nl", "kth.se", "chalmers.se")
REPOSTS = ("scholars4dev.com", "scholarshipsads.com", "opportunitydesk.org", "opportunitiesforafricans.com", "afterschoolafrica.com", "hotcourses.vn", "facebook.com",
           "blogspot.com", "wordpress.com", "medium.com", "wixsite.com", "weebly.com", "sites.google.com", "docs.google.com", "drive.google.com", "linkedin.com")
SHORTENERS = ("bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "shorturl.at", "rebrand.ly")
NEGATED = re.compile(r"\b(no|not|never|free of|without|beware|scam|fraud|không|chưa|miễn|cảnh giác|lừa đảo|giả mạo)\b", re.IGNORECASE)
RISKS = (
    (re.compile(r"western union|moneygram|gift card|\bbitcoin\b|\busdt\b|crypto wallet|thẻ cào", re.I), "Nhắc tới cách chuyển tiền khó truy vết"),
    (re.compile(r"(pay|transfer|deposit|send)\b.{0,40}\b(to (receive|claim|secure|release)|processing fee|release fee)|"
                r"(đóng|nộp|chuyển)\s+(tiền|phí|khoản).{0,40}(để nhận|giữ suất|giữ chỗ|giải ngân)", re.I), "Yêu cầu trả tiền để nhận học bổng"),
    (re.compile(r"guaranteed (scholarship|admission|award)|100% (scholarship )?(guarantee|success)|(cam kết|đảm bảo|bao)\s+(đỗ|đậu|trúng tuyển|nhận học bổng)", re.I), "Cam kết chắc chắn được nhận"),
    (re.compile(r"\b(otp|pin code|card number|cvv|internet banking)\b|mã otp|mật khẩu ngân hàng|số thẻ", re.I), "Hỏi thông tin ngân hàng nhạy cảm"),
)
CHECKS = (
    (re.compile(r"[\w.+-]+@(gmail|yahoo|hotmail|outlook|proton)\.\w+", re.I), "Dùng email miễn phí để liên hệ"),
    (re.compile(r"\b(whatsapp|telegram|zalo)\b", re.I), "Liên hệ qua ứng dụng nhắn tin"),
    (re.compile(r"application fee|registration fee|phí (nộp|xét|đăng ký|hồ sơ)", re.I), "Có nhắc tới phí nộp hồ sơ, cần xem ai thu"),
)
LEVELS = {"official": "Nguồn chính thức", "check": "Cần kiểm tra nguồn", "risk": "CÓ DẤU HIỆU RỦI RO"}


def belongs_to(host: str, domains: tuple[str, ...]) -> bool:
    return any(host == domain or host.endswith("." + domain) for domain in domains)


def assess_source(location: str, lines: list[str]) -> dict:
    """location is the final address after redirects, or a file name."""
    signals, parts = [], urlsplit(location if location.startswith(("http://", "https://")) else "")
    host = (parts.hostname or "").lower().removeprefix("www.")

    def add(kind: str, text: str, quote: str = "") -> None:
        signals.append({"kind": kind, "text": text, "quote": quote[:200]})

    if not host:
        add("check", "Không có link trang gốc, không biết file do ai phát hành")
    elif belongs_to(host, SHORTENERS):
        add("check", f"Link rút gọn ({host}), không thấy trang thật")
    elif belongs_to(host, REPOSTS):
        add("check", f"{host} là trang đăng lại hoặc ai cũng đăng được, cần tìm trang của đơn vị cấp")
    elif OFFICIAL.search(host) or belongs_to(host, KNOWN):
        add("good", f"{host} là tên miền của cơ quan nhà nước, trường học hoặc đơn vị cấp đã biết")
    else:
        add("check", f"Chưa biết {host} thuộc về ai")
    if parts.scheme == "http":
        add("check", "Trang không dùng https")
    for kind, rules in (("risk", RISKS), ("check", CHECKS)):
        for pattern, text in rules:
            quote = next((line for line in lines if pattern.search(line) and not NEGATED.search(line)), None)
            if quote:
                add(kind, text, quote)
    kinds = {item["kind"] for item in signals}
    return {"level": "risk" if "risk" in kinds else "official" if "good" in kinds else "check", "signals": signals}


def render_trust(trust: dict) -> list[str]:
    marks = {"good": "+", "check": "?", "risk": "!"}
    return [LEVELS[trust["level"]]] + [f"{marks[item['kind']]} {item['text']}" + (f': "{item["quote"]}"' if item["quote"] else "") for item in trust["signals"]]
