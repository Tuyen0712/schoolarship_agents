"""Conservative local validation. Quote presence never proves arbitrary semantics."""

from datetime import date, datetime
from decimal import Decimal
import re
import unicodedata

from pydantic import ValidationError

from .schemas import Scholarship
from .rules import Rule, StudentProfile, normalize_degree


def finding(field, status, reason, **details):
    errors = {"schema_invalid", "quote_not_found", "invalid_number", "invalid_date", "value_mismatch"}
    requires_review = status not in {"verified", "not_provided_by_source"}
    return {"field": field, "status": status, "reason": reason,
            "severity": "error" if status in errors else "review" if requires_review else "info",
            "requires_review": requires_review, **details}


def schema_errors(exc):
    # Do not duplicate entire documents or private profiles in error messages.
    return [finding(".".join(map(str, error["loc"])), "schema_invalid", error["type"])
            for error in exc.errors(include_input=False, include_context=False)]


def application_date_valid(value):
    if not isinstance(value, str):
        return False
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            date.fromisoformat(value)
            return True
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return "T" in value and parsed.utcoffset() is not None
    except ValueError:
        return False


# Vietnamese and English names. An unlisted spelling is never treated as proof of being outside the bloc.
EU_EEA_CITIZENSHIPS = frozenset({
    "áo", "bỉ", "bulgaria", "croatia", "síp", "cộng hòa séc", "séc", "đan mạch", "estonia", "phần lan", "pháp", "đức",
    "hy lạp", "hungary", "ireland", "ý", "italia", "latvia", "litva", "luxembourg", "malta", "hà lan", "ba lan",
    "bồ đào nha", "romania", "rumani", "slovakia", "slovenia", "tây ban nha", "thụy điển", "iceland", "liechtenstein", "na uy",
    "austria", "belgium", "cyprus", "czechia", "czech republic", "denmark", "finland", "france", "germany", "greece",
    "italy", "lithuania", "netherlands", "poland", "portugal", "spain", "sweden", "norway",
})
EFTA_ONLY_CITIZENSHIPS = frozenset({"thụy sĩ", "thụy sỹ", "switzerland"})


def citizenship_conflicts(facts):
    """Find outside-EU flags declared true for a recognized member-state citizenship."""
    citizenship = facts.get("citizenship")
    if not isinstance(citizenship, str):
        return []
    name = " ".join(unicodedata.normalize("NFC", citizenship).casefold().split())
    conflicts = []
    if facts.get("outside_eu_eea") is True and name in EU_EEA_CITIZENSHIPS:
        conflicts.append(("outside_eu_eea", "EU/EEA"))
    if facts.get("outside_eu_eea_efta") is True and name in EU_EEA_CITIZENSHIPS | EFTA_ONLY_CITIZENSHIPS:
        conflicts.append(("outside_eu_eea_efta", "EU/EEA/EFTA"))
    return conflicts


def validate_student(payload):
    try:
        student = StudentProfile.model_validate(payload)
    except ValidationError as exc:
        return None, {"schema_status": "schema_invalid", "fields": schema_errors(exc)}
    fields = []
    for key in ("gpa", "gpa_scale", "ielts"):
        value = getattr(student, key)
        state, reason = "verified", "Số hợp lệ về miền giá trị; chưa xác minh bảng điểm/chứng chỉ."
        if value is None:
            state, reason = "missing", "Hồ sơ chưa cung cấp."
        elif key == "gpa_scale" and value <= 0:
            state, reason = "invalid_number", "Thang GPA phải lớn hơn 0."
        elif key == "gpa" and (value < 0 or student.gpa_scale is not None and value > student.gpa_scale):
            state, reason = "invalid_number", "GPA âm hoặc vượt thang khai báo."
        elif key == "ielts" and (not 0 <= value <= 9 or value * 2 % 1):
            state, reason = "invalid_number", "IELTS phải trong 0..9, bước 0.5."
        elif key == "gpa" and student.gpa_scale is None:
            state, reason = "semantic_unverified", "Chưa có thang GPA; không tự quy đổi."
        fields.append(finding(key, state, reason))
    if not student.target_degree or not student.target_degree.strip():
        fields.append(finding("target_degree", "missing", "Thiếu bậc học muốn ứng tuyển; không suy từ current_degree hoặc degree cũ."))
    elif normalize_degree(student.target_degree) not in {"bachelor", "master", "phd"}:
        fields.append(finding("target_degree", "semantic_unverified", "Bậc học muốn ứng tuyển chưa được chuẩn hóa."))
    else:
        fields.append(finding("target_degree", "verified", "Bậc học muốn ứng tuyển đã được khai riêng và nhận diện."))
    for key in ("work_hours", "duration_years", "employment_commitment_years"):
        value = student.facts.get(key)
        if value is not None and (type(value) not in {int, float} or value < 0):
            fields.append(finding("facts." + key, "invalid_number", "Giá trị phải là số không âm; không tự ép kiểu."))
    for key in ("full_time", "nus_bachelor_applied", "transfer_student", "kth_first_choice",
                "application_fee_paid", "tuition_fee_liable", "chalmers_first_year_applied",
                "oxford_offer", "financial_need", "intends_return_home", "program_is_medicine",
                "outside_eu_eea", "outside_eu_eea_efta", "kth_program_eligible", "si_program_eligible", "work_experience"):
        value = student.facts.get(key)
        if value is not None and type(value) is not bool:
            fields.append(finding("facts." + key, "value_mismatch", "Dữ kiện này phải là true/false hoặc null, không ép chuỗi hay số thành boolean."))
    for key, bloc in citizenship_conflicts(student.facts):
        fields.append(finding("facts." + key, "value_mismatch", f"Quốc tịch đã khai thuộc {bloc} nhưng hồ sơ lại khai ở ngoài khối này; cần kiểm tra cả hai thông tin, không tự sửa."))
    for key in ("application_deadline", "unclassified_deadline", "supporting_documents", "university_application", "scholarship_application", "ucas_application"):
        if student.facts.get(key) is not None:
            fields.append(finding("facts." + key, "semantic_unverified", "Trường ngày cũ không xác định rõ học bổng và loại hồ sơ; cần nhập lại vào lịch nộp tương ứng, không tự chuyển dữ liệu."))
    for scholarship_key, events in student.applications.items():
        for event_key, entry in events.items():
            path = f"applications.{scholarship_key}.{event_key}.submitted_at"
            state, reason = "verified", "Ngày đã nộp hợp lệ về cấu trúc; chưa xác thực chứng từ."
            bad_date = any(value is not None and not application_date_valid(value)
                           for value in (entry.submitted_at, entry.planned_submission_at))
            if bad_date:
                state, reason = "invalid_date", "Ngày nộp/dự định nộp cần YYYY-MM-DD hoặc timestamp ISO có múi giờ."
            elif entry.submitted_at is not None and entry.status != "submitted":
                state, reason = "value_mismatch", "Có ngày đã nộp nhưng trạng thái chưa xác nhận đã nộp."
            elif entry.status == "submitted" and entry.submitted_at is None:
                state, reason = "missing", "Đã khai nộp hồ sơ nhưng thiếu ngày đã nộp; không dùng ngày dự định thay thế."
            elif entry.status in {"planned", "not_started"}:
                state, reason = "not_submitted", "Hồ sơ chưa nộp hoặc đang lên kế hoạch; đây không phải bằng chứng không đủ điều kiện."
            elif entry.status is None:
                state, reason = "missing", "Cần xác nhận trạng thái nộp hồ sơ cho mốc này."
            fields.append(finding(path, state, reason))
    return student, {"schema_status": "verified", "fields": fields}


def numeric_tokens(text):
    return set(re.findall(r"(?<!\w)\d+(?:[.,]\d+)*(?!\w)", text))


def validate_text(field, value, quote, document):
    if value is None:
        return finding(field, "missing", "Nguồn chưa cung cấp giá trị.")
    if not quote or quote not in document:
        return finding(field, "quote_not_found", "Quote không xuất hiện nguyên văn trong nguồn.")
    if not isinstance(value, str):
        return finding(field, "semantic_unverified", "Giá trị có cấu trúc được kiểm tra ở từng phần tử.")
    body = quote.split(":", 1)[1].strip() if ":" in quote else quote.strip()
    if value.strip() in {quote.strip(), body}:
        return finding(field, "verified", "Giá trị giữ nguyên toàn bộ nội dung quote hoặc nội dung sau nhãn.")
    if numeric_tokens(value) - numeric_tokens(quote):
        return finding(field, "value_mismatch", "Giá trị chứa số không có nguyên dạng trong quote; cần kiểm tra cách viết hoặc trích xuất lại.")
    return finding(field, "semantic_unverified", "Quote có thật nhưng Python chưa chứng minh diễn đạt lại giữ đúng nghĩa.")


def date_check(text):
    """Validate calendar dates, not event association or source freshness."""
    full = list(re.finditer(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", text))
    partial = list(re.finditer(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?![\d/])", text))
    try:
        for match in full:
            day, month, year = map(int, match.groups())
            date(year, month, day)
        for match in partial:
            day, month = map(int, match.groups())
            date(2000, month, day)  # Only check month/day; do not invent the missing year.
    except ValueError:
        return "invalid_date"
    if not full or partial:
        return "semantic_unverified"
    if len(full) == 2:
        values = [date(int(m[3]), int(m[2]), int(m[1])) for m in full]
        if values[0] > values[1]:
            return "invalid_date"
    return "verified"


def validate_deadline(item, index, document):
    prefix = f"deadlines.value[{index}]"
    quote = item.evidence_quote
    if quote not in document:
        return [finding(prefix, "quote_not_found", "Quote của mốc không có trong nguồn.")]
    fields = []
    if item.note is not None:
        fields.append(finding(prefix + ".note", "verified" if item.note in quote else "semantic_unverified",
                              "Ghi chú copy từ nguồn hoặc diễn giải cần xem lại; không dùng để tự tạo điều kiện loại."))
    if item.date_text not in quote:
        fields.append(finding(prefix + ".date_text", "value_mismatch", "Ngày/khoảng thời gian không được copy nguyên dạng từ quote."))
    else:
        state = date_check(item.date_text)
        fields.append(finding(prefix + ".date_text", state, "Kiểm tra ngày lịch; không suy năm cho ngày thiếu năm, không xác nhận trạng thái mở đơn."))
    clauses = [clause for clause in quote.split(";") if item.date_text in clause]
    event_text = clauses[0] if len(clauses) == 1 else quote
    for key in ("time_text", "timezone"):
        value = getattr(item, key)
        state = "missing" if value is None else "verified" if value in event_text else "value_mismatch"
        if value is None:
            pattern = r"\b\d{1,2}:\d{2}\b" if key == "time_text" else r"\b(?:CET|CEST|UTC|GMT)\b|giờ Anh|múi giờ"
            if not re.search(pattern, event_text):
                state = "not_provided_by_source"
        if key == "time_text" and value is not None:
            match = re.fullmatch(r"(\d{1,2}):(\d{2})", value)
            if match and (int(match[1]) > 23 or int(match[2]) > 59):
                state = "invalid_date"
            elif not match and state == "verified":
                state = "semantic_unverified"
        fields.append(finding(prefix + "." + key, state,
                              "Nguồn không nêu giờ/múi giờ cho mốc này; null là đúng và không tự chặn xét điều kiện."
                              if state == "not_provided_by_source" else "Giữ nguyên giờ/múi giờ nguồn; không suy UTC offset."))
    markers = {"university_application": ("Hồ sơ thạc sĩ", "Đăng ký vào Oxford qua UCAS"),
               "scholarship_application": ("hồ sơ học bổng SI", "nộp đơn học bổng"),
               "supporting_documents": ("hồ sơ chứng minh",)}
    # Multiple events can share one quote: marker presence alone does not bind a date to an event.
    stage_state = "missing" if item.stage is None else "semantic_unverified"
    if item.stage in markers:
        for marker in markers[item.stage]:
            for clause in quote.split(";"):
                if marker in clause and item.date_text in clause:
                    stage_state = "verified"
    fields.append(finding(prefix + ".stage", stage_state, "Chỉ xác minh loại mốc khi nhãn và ngày thuộc cùng mệnh đề nguồn."))
    status = item.application_status
    if status is not None:
        supported = f"applications currently {status}" in quote
        fields.append(finding(prefix + ".application_status", "verified" if supported else "semantic_unverified",
                              "Chỉ trạng thái được nguồn ghi nhận lúc thu thập; trạng thái hiện tại chưa xác minh."))
        fields.append(finding(prefix + ".current_application_status", "semantic_unverified", "Cần kiểm tra trang chính thức; không dùng closed lịch sử để loại hồ sơ."))
        if item.verification_required is not True:
            fields.append(finding(prefix + ".verification_required", "value_mismatch", "Trạng thái nguồn cần xác minh lại trước khi coi là hiện tại."))
    if item.stage is None and item.verification_required is not True:
        fields.append(finding(prefix + ".verification_required", "semantic_unverified", "Cần xác minh loại mốc chưa rõ."))
    return fields


def validate_scholarship(payload, document):
    try:
        record = Scholarship.model_validate(payload)
    except ValidationError as exc:
        return {"schema_status": "schema_invalid", "fields": schema_errors(exc), "requires_review": True}
    entries = record.model_dump(mode="json")
    eligibility = entries.pop("eligibility")
    entries.update({f"eligibility.{key}": value for key, value in eligibility.items()})
    fields = [validate_text(key, entry["value"], entry["evidence_quote"], document)
              for key, entry in entries.items() if key != "deadlines"]
    parent = record.deadlines
    fields.append(finding("deadlines", "missing" if parent.value is None else
                          "verified" if parent.evidence_quote in document else "quote_not_found",
                          "Quote cấp cha; từng mốc được kiểm tra riêng bên dưới."))
    for index, item in enumerate(parent.value or []):
        fields.extend(validate_deadline(item, index, document))
    return {"schema_status": "verified", "fields": fields,
            "requires_review": any(item["requires_review"] for item in fields),
            "limitations": "Kiểm tra xác định theo mẫu hỗ trợ; semantic_unverified không có nghĩa là sai. Không chứng minh mọi diễn giải tự do đúng ngữ nghĩa."}


# Exact source assertions with independently defined meanings. No token-only numeric matching.
# New wording must be reviewed and added explicitly, otherwise validation stays unknown.
SOURCE_FACTS = {
    "Người thuộc quốc gia ngoài EU/EEA/EFTA": ("facts.outside_eu_eea_efta", "equals", True),
    "Công dân ngoài EU/EEA": ("facts.outside_eu_eea", "equals", True),
    "chương trình thạc sĩ KTH đủ điều kiện": ("facts.kth_program_eligible", "equals", True),
    "Đăng ký ngành thạc sĩ đủ điều kiện": ("facts.si_program_eligible", "equals", True),
    "có kinh nghiệm làm việc": ("facts.work_experience", "equals", True),
    "Phải đăng ký chương trình cử nhân NUS": ("facts.nus_bachelor_applied", "equals", True),
    "không áp dụng cho sinh viên chuyển trường": ("facts.transfer_student", "equals", False),
    "Chọn chương trình thạc sĩ KTH đủ điều kiện làm nguyện vọng thứ nhất": ("facts.kth_first_choice", "equals", True),
    "nộp phí xét tuyển": ("facts.application_fee_paid", "equals", True),
    "thuộc diện đóng học phí": ("facts.tuition_fee_liable", "equals", True),
    "phải đóng học phí": ("facts.tuition_fee_liable", "equals", True),
    "Đăng ký năm đầu chương trình thạc sĩ tại Chalmers": ("facts.chalmers_first_year_applied", "equals", True),
    "Đã nhận thư mời học Oxford": ("facts.oxford_offer", "equals", True),
    "cần hỗ trợ tài chính": ("facts.financial_need", "equals", True),
    "dự định trở về quốc gia cư trú sau tốt nghiệp": ("facts.intends_return_home", "equals", True),
    "trừ Y khoa": ("facts.program_is_medicine", "equals", False),
    # Synthetic scholarship_x11_demo only.
    "Hồ sơ phải được nộp chậm nhất ngày 31/03/2027": ("applications.scholarship_x11_demo.scholarship_application.submitted_at", "on_or_before", "2027-03-31"),
    # Scholarships 6-10: reviewed against each dataset/*.txt line.
    "trừ công dân Thổ Nhĩ Kỳ": ('facts.citizenship', 'not_equals', 'Thổ Nhĩ Kỳ'),
    "người đã mất quốc tịch Thổ Nhĩ Kỳ": ('facts.lost_turkish_citizenship', 'equals', False),
    "Dưới 21 tuổi đối với bậc cử nhân": ('facts.age', 'maximum', 20),
    "Đã tốt nghiệp bậc học trước": ('facts.previous_level_graduated', 'equals', True),
    "sẽ tốt nghiệp trước tháng 8 của năm học hiện tại": ('facts.graduates_before_august', 'equals', True),
    "Không nhận người đang học tại đại học Thổ Nhĩ Kỳ ở cùng bậc học dự tuyển": ('facts.enrolled_turkish_university_same_level', 'equals', False),
    "ngành ngoài nhóm Khoa học Sức khỏe": ('facts.program_field', 'not_in', ['medicine', 'dentistry', 'pharmacy']),
    "70/100 đối với ngành ngoài nhóm Khoa học Sức khỏe": ('gpa', 'minimum', 70),
    "nhóm Khoa học Sức khỏe (Y, Nha, Dược)": ('facts.program_field', 'in', ['medicine', 'dentistry', 'pharmacy']),
    "90/100 đối với nhóm Khoa học Sức khỏe": ('gpa', 'minimum', 90),
    "Đã được nhận (kể cả tạm thời) vào chương trình thạc sĩ UT đủ điều kiện": ('facts.twente_program_admitted', 'equals', True),
    "loại trừ chương trình của khoa ITC": ('facts.twente_itc_program', 'equals', False),
    "chương trình dự bị thạc sĩ": ('facts.twente_premaster', 'equals', False),
    "Chưa từng tốt nghiệp chương trình nào của UT": ('facts.ut_graduate', 'equals', False),
    "không phải sinh viên UT hiện tại": ('facts.current_ut_student', 'equals', False),
    "Không thuộc diện học phí luật định": ('facts.statutory_fee_eligible', 'equals', False),
    "không đủ điều kiện vay sinh viên Hà Lan": ('facts.dutch_student_loan_eligible', 'equals', False),
    "IELTS Academic 6.5 tổng điểm": ('ielts', 'minimum', 6.5),
    "6.0 ở từng phần thi": ('facts.ielts_min_section', 'minimum', 6.0),
    "TOEFL iBT thi trước tháng 01/2026 đạt 100 tổng điểm": ('facts.toefl_ibt', 'minimum', 100),
    "25 ở từng phần thi": ('facts.toefl_ibt_min_section', 'minimum', 25),
    "chứng chỉ khác UT chấp nhận và đạt ngưỡng riêng": ('facts.ut_other_certificate_met', 'equals', True),
    "thuộc diện miễn chính thức của UT": ('facts.ut_english_exempt', 'equals', True),
    "toàn thời gian": ('facts.full_time', 'equals', True),
    "Công dân một nước trong danh sách": ('facts.citizenship', 'in', ['Bangladesh', 'Belize', 'Botswana', 'Dominica', 'Eswatini', 'Fiji', 'Gabon', 'Ghana', 'Grenada', 'Guyana', 'Ấn Độ', 'Jamaica', 'Kenya', 'Kiribati', 'Lesotho', 'Malawi', 'Malaysia', 'Maldives', 'Mauritius', 'Montserrat', 'Mozambique', 'Namibia', 'Nauru', 'Nigeria', 'Pakistan', 'Papua New Guinea', 'Rwanda', 'Saint Helena', 'Saint Lucia', 'Saint Vincent và Grenadines', 'Samoa', 'Sierra Leone', 'Quần đảo Solomon', 'Nam Phi', 'Sri Lanka', 'Tanzania', 'Gambia', 'Togo', 'Tonga', 'Tuvalu', 'Uganda', 'Vanuatu', 'Zambia']),
    "người được một nước trong danh sách cấp quy chế tị nạn": ('facts.commonwealth_refugee_status', 'equals', True),
    "thường trú tại một nước trong danh sách": ('facts.permanent_residence_country', 'in', ['Bangladesh', 'Belize', 'Botswana', 'Dominica', 'Eswatini', 'Fiji', 'Gabon', 'Ghana', 'Grenada', 'Guyana', 'Ấn Độ', 'Jamaica', 'Kenya', 'Kiribati', 'Lesotho', 'Malawi', 'Malaysia', 'Maldives', 'Mauritius', 'Montserrat', 'Mozambique', 'Namibia', 'Nauru', 'Nigeria', 'Pakistan', 'Papua New Guinea', 'Rwanda', 'Saint Helena', 'Saint Lucia', 'Saint Vincent và Grenadines', 'Samoa', 'Sierra Leone', 'Quần đảo Solomon', 'Nam Phi', 'Sri Lanka', 'Tanzania', 'Gambia', 'Togo', 'Tonga', 'Tuvalu', 'Uganda', 'Vanuatu', 'Zambia']),
    "bằng đại học đầu tiên từ hạng 2:1 trở lên": ('facts.uk_degree_class', 'in', ['first', 'upper_second']),
    "hạng 2:2": ('facts.uk_degree_class', 'equals', 'lower_second'),
    "kèm bằng sau đại học liên quan": ('facts.relevant_postgraduate_degree', 'equals', True),
    "Chưa từng học hoặc làm việc từ một năm học trở lên tại nước thu nhập cao": ('facts.high_income_country_year', 'equals', False),
    "Không đủ khả năng tài chính để học tại Anh nếu không có học bổng": ('facts.financial_need', 'equals', True),
    "Sẵn sàng bắt đầu học tại Anh khi năm học tháng 09/2027 bắt đầu": ('facts.available_september_2027', 'equals', True),
    "Phải đồng thời đăng ký khóa học được duyệt tại đại học tham gia": ('facts.csc_course_applied', 'equals', True),
    "Công dân Việt Nam": ('facts.citizenship', 'equals', 'Việt Nam'),
    "không mang hai quốc tịch": ('facts.dual_citizenship', 'equals', False),
    "cư trú ở Việt Nam trong suốt quá trình dự tuyển": ('facts.resident_in_vietnam', 'equals', True),
    "Đã tốt nghiệp đại học": ('facts.bachelor_completed', 'equals', True),
    "ít nhất 2 năm kinh nghiệm làm việc sau khi tốt nghiệp đại học": ('facts.post_graduation_work_years', 'minimum', 2),
    "trừ y dược, nha khoa và y tá": ('facts.program_field', 'not_in', ['medicine', 'pharmacy', 'dentistry', 'nursing']),
    "IELTS từ 6.5": ('ielts', 'minimum', 6.5),
    "TOEFL iBT từ 80": ('facts.toefl_ibt', 'minimum', 80),
    "TOEFL Essentials từ 8.5": ('facts.toefl_essentials', 'minimum', 8.5),
    "Duolingo từ 110": ('facts.duolingo', 'minimum', 110),
    "Ứng viên quốc tế không mang quốc tịch Pháp; người có hai quốc tịch, trong đó có quốc tịch Pháp, không đủ điều kiện": ('facts.has_french_nationality', 'equals', False),
    "Không quá 35 tuổi ở bậc tiến sĩ": ('facts.age', 'maximum', 35),
    "Thuộc một trong bảy lĩnh vực: Sinh học và Sức khỏe; Chuyển đổi sinh thái; Toán học và Công nghệ số; Khoa học kỹ thuật; Lịch sử, ngôn ngữ và văn minh Pháp; Luật và Khoa học chính trị; Kinh tế và Quản lý": ('facts.eiffel_field', 'in', ['biology_health', 'ecological_transition', 'mathematics_digital', 'engineering_sciences', 'french_history_language_civilization', 'law_political_science', 'economics_management']),
    "Hồ sơ phải do một cơ sở giáo dục đại học Pháp nộp": ('facts.eiffel_institution_support', 'equals', True),
    "Chỉ nhận người nộp lần đầu ở bậc tiến sĩ": ('facts.eiffel_first_phd_application', 'equals', True),
    "Suất 12 hoặc 18 tháng mở cho mọi ứng viên": ('facts.eiffel_duration_months', 'in', [12, 18]),
    "suất 36 tháng": ('facts.eiffel_duration_months', 'equals', 36),
    "chỉ dành cho người chưa học tại Pháp và chưa ghi danh ở cơ sở Pháp": ('facts.enrolled_in_france', 'equals', False),
}

# GPA assertions are only comparable on the scale the source states.
SOURCE_GPA_SCALES = {
    "70/100 đối với ngành ngoài nhóm Khoa học Sức khỏe": 100,
    "90/100 đối với nhóm Khoa học Sức khỏe": 100,
}

# These exact local source lines establish the context for the controlled boolean facts.
# A matching phrase inside a different/negated sentence is not enough to verify semantics.
SOURCE_CONTEXTS = {
    "Điều kiện: Kết quả trung học xuất sắc, có năng lực lãnh đạo và hoạt động ngoại khóa. Phải đăng ký chương trình cử nhân NUS; không áp dụng cho sinh viên chuyển trường. Để gia hạn cần GPA tối thiểu 3,50 hoặc tương đương và hạnh kiểm tốt. Nhận MOE Tuition Grant có nghĩa vụ làm việc 3 năm cho công ty đăng ký tại Singapore.",
    "Điều kiện: Chọn chương trình thạc sĩ KTH đủ điều kiện làm nguyện vọng thứ nhất và nộp phí xét tuyển. Xét thành tích học tập, trường cử nhân, nghiên cứu, kinh nghiệm, giải thưởng, hoạt động và đóng góp cho phát triển bền vững.",
    "Đối tượng: Người thuộc quốc gia ngoài EU/EEA/EFTA và phải đóng học phí.",
    "Đối tượng: Công dân ngoài EU/EEA phải đóng học phí.",
    "Điều kiện: Đăng ký ngành thạc sĩ đủ điều kiện, thuộc diện đóng học phí; có kinh nghiệm làm việc (đa số quốc gia cần ít nhất 3.000 giờ trước tháng 02/2027) và kinh nghiệm lãnh đạo. Có một số trường hợp loại trừ liên quan đến thời gian sống, học ở Thụy Điển và từng nhận học bổng SI.",
    "Điều kiện: Đăng ký năm đầu chương trình thạc sĩ tại Chalmers. Xét thành tích học tập, uy tín trường đã học và thứ tự ưu tiên khi nộp đơn.",
    "Điều kiện: Đã nhận thư mời học Oxford, có năng lực học thuật rất cao, cần hỗ trợ tài chính, có đóng góp xã hội và dự định trở về quốc gia cư trú sau tốt nghiệp. Ưu tiên người chưa học bậc đại học.",
    "Bậc học: Cử nhân, trừ Y khoa",
    "Điều kiện: Hồ sơ phải được nộp chậm nhất ngày 31/03/2027.",
    "Đối tượng: Công dân mọi quốc gia, trừ công dân Thổ Nhĩ Kỳ và người đã mất quốc tịch Thổ Nhĩ Kỳ.",
    "Điều kiện: Dưới 21 tuổi đối với bậc cử nhân. Đã tốt nghiệp bậc học trước, hoặc sẽ tốt nghiệp trước tháng 8 của năm học hiện tại. Không nhận người đang học tại đại học Thổ Nhĩ Kỳ ở cùng bậc học dự tuyển.",
    "GPA đầu vào tối thiểu: 70/100 đối với ngành ngoài nhóm Khoa học Sức khỏe; 90/100 đối với nhóm Khoa học Sức khỏe (Y, Nha, Dược).",
    "Đối tượng: Công dân ngoài EU/EEA, thuộc các nước được liệt kê trên trang học bổng.",
    "Điều kiện: Đã được nhận (kể cả tạm thời) vào chương trình thạc sĩ UT đủ điều kiện, nhập học tháng 09/2027; loại trừ chương trình của khoa ITC và chương trình dự bị thạc sĩ. Chưa từng tốt nghiệp chương trình nào của UT và không phải sinh viên UT hiện tại. Không thuộc diện học phí luật định và không đủ điều kiện vay sinh viên Hà Lan. Thuộc nhóm 5–10% đứng đầu khóa tốt nghiệp tại trường đã học.",
    "IELTS tối thiểu: IELTS Academic 6.5 tổng điểm và 6.0 ở từng phần thi; hoặc TOEFL iBT thi trước tháng 01/2026 đạt 100 tổng điểm và 25 ở từng phần thi; hoặc chứng chỉ khác UT chấp nhận và đạt ngưỡng riêng (TOEFL iBT thang mới, Cambridge C1/C2, PTE Academic, LanguageCert Academic); hoặc thuộc diện miễn chính thức của UT.",
    "Bậc học: Thạc sĩ toàn thời gian",
    "Đối tượng: Công dân một nước trong danh sách, hoặc người được một nước trong danh sách cấp quy chế tị nạn; đồng thời thường trú tại một nước trong danh sách. Danh sách: Bangladesh, Belize, Botswana, Dominica, Eswatini, Fiji, Gabon, Ghana, Grenada, Guyana, Ấn Độ, Jamaica, Kenya, Kiribati, Lesotho, Malawi, Malaysia, Maldives, Mauritius, Montserrat, Mozambique, Namibia, Nauru, Nigeria, Pakistan, Papua New Guinea, Rwanda, Saint Helena, Saint Lucia, Saint Vincent và Grenadines, Samoa, Sierra Leone, Quần đảo Solomon, Nam Phi, Sri Lanka, Tanzania, Gambia, Togo, Tonga, Tuvalu, Uganda, Vanuatu, Zambia.",
    "Điều kiện: Đến tháng 09/2027 có bằng đại học đầu tiên từ hạng 2:1 trở lên, hoặc hạng 2:2 kèm bằng sau đại học liên quan (thường là thạc sĩ). Chưa từng học hoặc làm việc từ một năm học trở lên tại nước thu nhập cao. Không đủ khả năng tài chính để học tại Anh nếu không có học bổng. Sẵn sàng bắt đầu học tại Anh khi năm học tháng 09/2027 bắt đầu. Phải đồng thời đăng ký khóa học được duyệt tại đại học tham gia. Có quy định loại trừ đối với nhân viên, cựu nhân viên và người thân của nhân viên Chính phủ Anh; cựu nhân viên có thể nộp sau ba năm nghỉ việc.",
    "Đối tượng: Công dân Việt Nam, không mang hai quốc tịch và cư trú ở Việt Nam trong suốt quá trình dự tuyển.",
    "Điều kiện: Đã tốt nghiệp đại học. Có ít nhất 2 năm kinh nghiệm làm việc sau khi tốt nghiệp đại học, tính đến thời điểm nộp hồ sơ. Hỗ trợ tất cả các ngành, trừ y dược, nha khoa và y tá.",
    "IELTS tối thiểu: IELTS từ 6.5; hoặc TOEFL iBT từ 80; hoặc TOEFL Essentials từ 8.5; hoặc Duolingo từ 110.",
    "Đối tượng: Ứng viên quốc tế không mang quốc tịch Pháp; người có hai quốc tịch, trong đó có quốc tịch Pháp, không đủ điều kiện.",
    "Điều kiện: Không quá 35 tuổi ở bậc tiến sĩ. Thuộc một trong bảy lĩnh vực: Sinh học và Sức khỏe; Chuyển đổi sinh thái; Toán học và Công nghệ số; Khoa học kỹ thuật; Lịch sử, ngôn ngữ và văn minh Pháp; Luật và Khoa học chính trị; Kinh tế và Quản lý. Hồ sơ phải do một cơ sở giáo dục đại học Pháp nộp, ứng viên không tự nộp. Chỉ nhận người nộp lần đầu ở bậc tiến sĩ. Người đang học tại Pháp vẫn được xét ở bậc tiến sĩ, ưu tiên người đang học ở nước ngoài. Suất 12 hoặc 18 tháng mở cho mọi ứng viên; suất 36 tháng chỉ dành cho người chưa học tại Pháp và chưa ghi danh ở cơ sở Pháp.",
}


def validate_rule_evidence(rule: Rule, record: Scholarship, document: str):
    data = record.model_dump(mode="json")
    for key in rule.scholarship_field.split("."):
        data = data.get(key) if isinstance(data, dict) else None
    if not isinstance(data, dict) or not data.get("evidence_quote") or data.get("value") is None:
        return "missing", "Trường trích xuất chưa có dữ liệu/bằng chứng."
    if rule.evidence_quote not in document or data["evidence_quote"] not in document or rule.evidence_quote not in data["evidence_quote"]:
        return "quote_not_found", "Quote luật hoặc liên kết tới quote trích xuất chưa xác minh."
    if rule.operator == "manual":
        # Unsupported numeric claims remain errors even for manually assessed conditions.
        if type(rule.expected) in {int, float}:
            candidates = set()
            for token in numeric_tokens(rule.evidence_span):
                for representation in (token.replace(",", "."), token.replace(".", "").replace(",", ".")):
                    try:
                        candidates.add(Decimal(representation))
                    except ArithmeticError:
                        pass
            if Decimal(str(rule.expected)) not in candidates:
                return "value_mismatch", "Giá trị số của luật không có trong mệnh đề bằng chứng."
        if rule.unit == "date" and isinstance(rule.expected, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", rule.expected):
            try:
                parsed = date.fromisoformat(rule.expected)
            except ValueError:
                return "invalid_date", "Ngày của luật không hợp lệ."
            if parsed.strftime("%d/%m/%Y") not in rule.evidence_span:
                return "value_mismatch", "Ngày luật không khớp ngày trong mệnh đề nguồn."
        return "semantic_unverified", rule.note
    field_check = validate_text(rule.scholarship_field, data["value"], data["evidence_quote"], document)
    if field_check["status"] != "verified":
        return field_check["status"], field_check["reason"]
    fact = None
    if rule.evidence_quote not in document.splitlines():
        return "semantic_unverified", "Luật tự động cần nguyên dòng nguồn để giữ ngữ cảnh và phủ định."
    if rule.student_field == "target_degree":
        match = re.fullmatch(r"Bậc học: (Cử nhân|Thạc sĩ|Tiến sĩ)(?: toàn thời gian(?: 1–2 năm thuộc danh mục đủ điều kiện)?|, trừ Y khoa)?", rule.evidence_span)
        if match and rule.evidence_span == rule.evidence_quote:
            fact = ("target_degree", "equals", normalize_degree(match[1]))
    elif rule.evidence_span == "toàn thời gian" and rule.evidence_quote in {
        "Bậc học: Cử nhân toàn thời gian", "Bậc học: Thạc sĩ toàn thời gian 1–2 năm thuộc danh mục đủ điều kiện"
    }:
        fact = ("facts.full_time", "equals", True)
    elif rule.evidence_span == "1–2 năm" and rule.evidence_quote == "Bậc học: Thạc sĩ toàn thời gian 1–2 năm thuộc danh mục đủ điều kiện":
        fact = ("facts.duration_years", "between", [1, 2])
    elif rule.evidence_span in SOURCE_FACTS and rule.evidence_quote in SOURCE_CONTEXTS:
        fact = SOURCE_FACTS[rule.evidence_span]
        if rule.evidence_span in SOURCE_GPA_SCALES and rule.gpa_scale != SOURCE_GPA_SCALES[rule.evidence_span]:
            return "value_mismatch", "Thang GPA của luật không khớp thang trong nguồn."
    elif rule.student_field in {"gpa", "ielts"} and rule.evidence_span == rule.evidence_quote:
        # Full anchored admission assertions only: never accept a renewal GPA or unrelated number.
        if rule.student_field == "ielts":
            match = re.fullmatch(r"IELTS tối thiểu: (\d(?:[.,][05])?)\.?", rule.evidence_span)
            if match:
                fact = ("ielts", "minimum", float(Decimal(match[1].replace(",", "."))))
        else:
            match = re.fullmatch(r"GPA đầu vào tối thiểu: (\d+(?:[.,]\d+)?)/(\d+(?:[.,]\d+)?)\.?", rule.evidence_span)
            if match and float(match[2].replace(",", ".")) == rule.gpa_scale:
                fact = ("gpa", "minimum", float(match[1].replace(",", ".")))
    if fact is None:
        return "semantic_unverified", "Chưa có bộ phân tích xác định cho mệnh đề/toán tử này; cần rà soát thủ công."
    expected_field, expected_operator, expected_value = fact
    same_type = type(expected_value) is type(rule.expected) or type(expected_value) in {int, float} and type(rule.expected) in {int, float}
    if (rule.student_field, rule.operator) != (expected_field, expected_operator) or not same_type or rule.expected != expected_value:
        return "value_mismatch", "Toán tử/giá trị luật không khớp mệnh đề nguồn đã phân tích."
    return "verified", "Quote, nội dung trích xuất và mệnh đề luật khớp mẫu xác định."
