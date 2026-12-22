# B1.1 và B1.2

## B1.1 — Data & Schema Consistency

- target_degree dùng bachelor/master/phd hoặc null. Alias tiếng Việt được chuẩn hóa ở đầu vào Pydantic; dữ liệu mock đã lưu mã chuẩn. Giá trị ngoài tập này bị báo schema_invalid, không âm thầm đánh trượt học bổng. Không dùng current_degree hoặc degree cũ thay thế khi target_degree thiếu.
- stage chỉ nhận university_application, scholarship_application, supporting_documents hoặc null. Không nhận nhãn tự do như “Hạn chung”. File mẫu và JSON Schema đã đồng bộ với Pydantic.
- verification_required là boolean, không nhận null hoặc chuỗi. stage=null hoặc có trạng thái nguồn open/closed thì Python bật true và thêm ghi chú mặc định nếu chưa có. Đây là chuẩn hóa chỉ dẫn xử lý, không bổ sung dữ kiện nguồn. Không đoán loại hồ sơ, ngày hoặc múi giờ. verification_required=true mà không có lý do suy ra được hoặc ghi chú sẽ bị từ chối.
- Null cho giờ/múi giờ không được nguồn nêu vẫn là not_provided_by_source, requires_review=false. Null của stage hoặc target_degree vẫn cần xác minh. Nếu nguồn nêu giờ nhưng giá trị bị bỏ sót, không coi null là hợp lệ. Các kiểm tra này giữ ở lớp validation, không dùng một quy tắc chung cho mọi null.

Thay đổi tương thích: JSON cũ có stage tiếng Việt tự do hoặc verification_required=null không còn đúng schema mới. File output của lần chạy trước được giữ nguyên để bảo toàn nhật ký; cần chạy lại khi muốn output mới. Không gán lại metadata/metrics cho dữ liệu đã chỉnh.

## B1.2 — Rule Evaluation

- 25 luật tự động và 48 manual vẫn tách riêng. Luật manual bắt buộc có review_reason; không suy loại lý do từ expected=null. Luật tự động không nhận review_reason của manual.
- Giá trị kỳ vọng của luật bậc học phải ở dạng mã chuẩn. Bộ luật chỉ được tự đánh giá khi phép kiểm tra bằng chứng xác minh được toán tử và giá trị.
- Nhóm AND/OR yêu cầu đủ check cho từng ID, không lặp ID, không nhận trạng thái ngoài pass/fail/unknown. Schema từ chối chu kỳ và tham chiếu thiếu.
- AND fail khi có nhánh fail; OR chỉ fail khi mọi nhánh fail. OR có pass thì pass dù nhánh khác unknown. Điều kiện preference/renewal/obligation không đi vào cây bắt buộc.
- False khác null; bool không được dùng làm điểm số. Thiếu hồ sơ hoặc bằng chứng chưa khớp tạo unknown, không tự tạo fail. Điều kiện có phạm vi nguồn chưa đủ vẫn manual.

## Kiểm thử đã thực hiện

Chạy `python -m unittest discover -s tests -p test_b1_consistency.py -v` trong .venv: **40 tests đạt**, gồm 28 ca kỳ vọng và 12 kiểm thử bổ sung. Có kiểm tra đủ 18 tổ hợp hai trạng thái AND/OR, nhóm lồng nhau, sai cây, null, boolean/number, alias bậc học, giá trị luật sai bằng chứng và JSON Schema khớp Pydantic.

Báo cáo: `data/evaluation/b1_test_report.json`. Bộ chạy: `tests/test_b1_consistency.py`. Schema xuất lại bằng `scripts/export_schema.py` và được kiểm tra khớp model.

Không gọi LLM/API, không tạo lại baseline_results.json. Kết quả này chỉ xác nhận các ca B1 đã chạy, không khẳng định toàn bộ bộ kiểm thử lịch sử tương thích hay độ chính xác trên dữ liệu thật. Các test cũ viết theo schema v2 chưa được chuyển đổi toàn bộ trong đợt này. Chưa bật coverage_complete cho 5 policy thật và chưa xác minh tương thích API trực tiếp với schema mới.
