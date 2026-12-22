# Eligibility rules và validation v3

**Cập nhật dataset 20/12/2026:** hiện có 10 học bổng thật và 1 học bổng giả lập, 154 luật (88 tự động, 66 manual) và 28 hồ sơ. Năm học bổng mới dùng `in`, `not_in`, `not_equals`, `minimum`, `maximum` và nhóm OR; xem [mô tả dataset](dataset_expansion.md). Các số 73 luật, 5 học bổng và 10 hồ sơ bên dưới mô tả phiên bản trước.

Cập nhật mới nhất: xem [baseline_followup.md](baseline_followup.md). Bộ hồ sơ giả lập đã được chuyển sang current_degree/target_degree và facts. Có 25 luật tự động, 48 manual; 28 ca kỳ vọng mới chỉ được soạn, chưa chạy.

Bản này chỉ được chỉnh file và đọc rà soát; chưa chạy pipeline, API hoặc kiểm thử. Không dùng số liệu của `data/processed/baseline_results.json` để mô tả kết quả phiên bản v3.

## Luồng xử lý

Tài liệu → Extraction (một request LLM) → validation Python → luật nguyên tử → nhóm AND/OR → kết quả và checklist. Validation nằm trong engine, không thêm lần gọi LLM. `agents/verification.py` vẫn chỉ kiểm tra quote nguyên văn; lớp kiểm tra bổ sung nằm ở `src/scholarship_extractor/validation.py`.

## Hợp đồng luật

Pydantic: `src/scholarship_extractor/rules.py`. Dữ liệu: `data/rules/scholarship_rules.json` (73 luật, 5 học bổng).

| Trường | Ý nghĩa |
|---|---|
| `id`, `label` | Mã duy nhất và tên một điều kiện |
| `condition_type` | `mandatory`, `selection`, `preference`, `renewal`, `obligation`, `informational` |
| `student_field` | Trường hồ sơ trực tiếp hoặc `facts.<name>`; null khi chưa thể đối chiếu |
| `operator` | `equals`, `not_equals`, `in`, `not_in`, `between`, `minimum`, `maximum`, `before`, `on_or_before`, `manual` |
| `expected` | Giá trị scalar, danh sách cho membership, hoặc null khi nguồn chưa rõ |
| `unit`, `gpa_scale` | Đơn vị và thang điểm nếu có; không suy hoặc tự quy đổi |
| `applicability` | Phạm vi điều kiện, ví dụ yêu cầu giờ làm việc phụ thuộc quốc tịch |
| `scholarship_field` | Liên kết tới trường trích xuất |
| `evidence_quote` | Nguyên dòng nguồn giữ cả ngữ cảnh, ngoại lệ, phủ định |
| `evidence_span` | Đoạn nguyên văn trong quote hỗ trợ riêng mệnh đề này |
| `note` | Hướng dẫn đối chiếu hoặc điều cần xác minh |

Ví dụ KTH, một luật thay cho việc gộp tất cả yêu cầu vào một chuỗi:

```json
{
  "id": "application_fee",
  "label": "Đã nộp phí xét tuyển",
  "condition_type": "mandatory",
  "student_field": "facts.application_fee_paid",
  "operator": "equals",
  "expected": true,
  "scholarship_field": "eligibility.requirements",
  "evidence_quote": "Điều kiện: Chọn chương trình thạc sĩ KTH đủ điều kiện làm nguyện vọng thứ nhất và nộp phí xét tuyển. Xét thành tích học tập, trường cử nhân, nghiên cứu, kinh nghiệm, giải thưởng, hoạt động và đóng góp cho phát triển bền vững.",
  "evidence_span": "nộp phí xét tuyển",
  "note": "Xác nhận chứng từ nộp phí."
}
```

Chỉ các luật `mandatory` xuất hiện trong cây xét điều kiện. Các loại còn lại được báo cáo riêng theo `condition_type`, không tự gây kết luận ineligible. Cụ thể:

- NUS: GPA 3,50 thuộc gia hạn; nghĩa vụ làm việc 3 năm thuộc nghĩa vụ sau khi nhận MOE Tuition Grant.
- Oxford: “chưa học bậc đại học” là ưu tiên, không phải điều kiện loại đầu vào.
- SISGP: chưa tự áp 3.000 giờ cho mọi quốc tịch; ba nhóm loại trừ về sống, học, nhận SI được tách riêng nhưng chưa đủ chi tiết để tự đánh trượt.
- KTH: mốc 15/01 chưa xác định loại hồ sơ; mốc hồ sơ chứng minh được tách riêng.
- Chalmers: trạng thái closed thuộc thông tin nguồn lịch sử; không phải bằng chứng hồ sơ không đủ điều kiện.

## Nhóm và logic ba trạng thái

Mỗi policy có `groups` và `root_group`. `members` tham chiếu ID luật hoặc nhóm con. Pydantic từ chối ID trùng, tham chiếu không tồn tại, chu kỳ, nhánh dùng lặp, nhóm không tới được từ gốc, luật mandatory bị bỏ sót và luật không bắt buộc lọt vào cây.

| Các trạng thái con | AND | OR |
|---|---|---|
| pass, pass | pass | pass |
| pass, unknown | unknown | pass |
| fail, unknown | fail | unknown |
| fail, pass | fail | pass |
| fail, fail | fail | fail |
| unknown, unknown | unknown | unknown |

Bộ dữ liệu hiện tại dùng các nhóm AND theo nguồn. Engine hỗ trợ OR, nhưng không tự thêm lựa chọn thay thế khi tài liệu không nêu. Khi nguồn mới nêu hai đường đủ điều kiện thay thế nhau, dùng một nhóm OR chứa hai luật/nhóm tương ứng; không đặt hai điều kiện đó song song dưới AND.

`ineligible` cần cây bắt buộc fail và định danh học bổng đã xác minh. Một nhánh OR fail riêng lẻ không đủ. `eligible` cần cây pass, coverage_complete=true và kiểm tra quote đạt. Còn lại là needs_review. Cả 5 policy hiện vẫn coverage_complete=false vì tài liệu tóm tắt chưa bao phủ mọi yêu cầu.

## Validation

| Trạng thái | Ý nghĩa |
|---|---|
| `verified` | Đạt đúng phép kiểm tra được mô tả; không hàm ý đã xác thực chứng chỉ ngoài đời |
| `missing` | Chưa có dữ liệu cần thiết cho đối chiếu |
| `not_provided_by_source` | Nguồn không nêu giờ/múi giờ cho mốc này; null là đúng, không tự yêu cầu rà soát |
| `schema_invalid` | Sai kiểu hoặc cấu trúc Pydantic |
| `quote_not_found` | Quote không xuất hiện nguyên văn |
| `invalid_number` | Số không hợp lệ theo miền dữ liệu |
| `invalid_date` | Ngày/giờ không hợp lệ |
| `value_mismatch` | Giá trị, kiểu hoặc toán tử không khớp bằng chứng đã phân tích |
| `semantic_unverified` | Quote có thể đúng nhưng chưa chứng minh ngữ nghĩa |

`validation.fields` chứa kiểm tra trích xuất; `student_validation.fields` chứa kiểm tra hồ sơ; mỗi check có `validation_status`. Các vấn đề không bị đổi thành fail của điều kiện học bổng. Lỗi hồ sơ sai schema tạo needs_review với checks rỗng, yêu cầu sửa hồ sơ trước khi đánh giá.

Kiểm tra số: không ép chuỗi/bool thành điểm; từ chối NaN/infinity ở schema; kiểm tra GPA không âm, không vượt thang, không tự đổi thang; IELTS 0–9 theo bước 0,5. Không coi thiếu điểm là 0.

Kiểm tra ngày: ngày lịch thực, năm nhuận, giờ 00:00–23:59; không tự bổ sung năm hoặc múi giờ. Ngày từng phần như 08/02 trong khoảng của SI vẫn chưa xác minh đầy đủ. Thứ tự hai ngày đầy đủ trong một khoảng được kiểm tra. Mốc còn mơ hồ và trạng thái mở đơn cần xác minh hiện tại.

Kiểm tra value/quote: so nguyên nội dung sau nhãn, phát hiện số không được quote hỗ trợ, dùng mẫu có neo đầy đủ cho bậc học và ngưỡng GPA/IELTS đầu vào. Boolean chỉ được tự đánh giá với các mệnh đề/ngữ cảnh nguồn nằm trong bảng hỗ trợ. Giá trị luật và toán tử phải khớp kết quả phân tích nguồn; không chỉ kiểm tra một con số xuất hiện đâu đó trong quote. Diễn đạt tự do, tiêu chí định tính, mốc chưa rõ, điều kiện phụ thuộc quốc tịch hoặc toán tử chưa có parser chứng minh ngữ nghĩa đều giữ semantic_unverified.

Đây chưa phải kiểm chứng ngữ nghĩa tổng quát. Ngay cả verified cũng không xác minh độ chính xác của trang tổng hợp hoặc sự thật trong lời khai sinh viên. Thêm nguồn/cách diễn đạt mới cần mở rộng parser có kiểm soát; không bật tự động chỉ bằng cách đặt cờ đã duyệt.

## Hồ sơ và chuyển đổi

Theo yêu cầu người dùng, 10 hồ sơ giả lập đã có `target_degree` và `current_degree` riêng, gpa_scale và facts giả lập; tất cả có data_origin=synthetic. Hai khóa degree cũ còn được chấp nhận để chuyển đổi nhưng không dùng thay target_degree. Thiếu target_degree thì điều kiện bậc học là unknown. Không coi bộ dữ liệu mới hoặc kết quả tương lai là dữ liệu sinh viên thật.

Các dữ kiện khác được khai tường minh trong `facts`, ví dụ `application_fee_paid: true`, `oxford_offer: false`. Không suy chúng từ highlights. Ngày nộp trong facts dùng YYYY-MM-DD; đối chiếu giờ/múi giờ vẫn cần kiểm tra riêng.

Output v3 dùng `evidence_completeness`: complete, partial, insufficient; giữ criteria_groups và checklist, bỏ completeness dạng điểm và needs_review_ranking. Bộ luật v2 cần chuyển cấu trúc trước khi dùng engine v3. Recommendation Agent được cập nhật để đọc nhóm và loại điều kiện; hồ sơ schema_invalid phải sửa trước khi gọi LLM 2.

## Lệnh tham khảo (chưa chạy)

```powershell
python -m agents.validation --kind scholarship --input examples/scholarships.json --record-index 1 --source dataset/scholarship_2_kth.txt --output data/processed/kth_validation.json
python -m agents.validation --kind student --input dataset/student_profile/students_mock_data.json --record-index 0 --output data/processed/student_validation.json
```

CLI nhận một scholarship/student thô hoặc phần tử của mảng; không nhận toàn bộ batch baseline làm một scholarship. Exit 0 khi không có finding nào yêu cầu rà soát (verified hoặc not_provided_by_source), 1 khi cần xem lại, 2 khi đầu vào/lệnh không đọc được. Đây là lệnh để dùng sau khi được phép chạy, không phải nhật ký kiểm thử.
