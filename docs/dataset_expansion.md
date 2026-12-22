# Dataset mở rộng: 28 hồ sơ, 10 học bổng

## Năm học bổng mới

Thông tin thu thập ngày 20/12/2026. Mỗi học bổng có tài liệu trong `dataset/`, bản trích xuất mẫu trong `examples/scholarships.json`, luật trong `data/rules/scholarship_rules.json` và kỳ vọng trong `data/evaluation/dataset_cases.json`.

| File | Bậc | Dạng luật bổ sung | Hạn theo nguồn |
|---|---|---|---|
| `scholarship_6_turkiye.txt` | Cử nhân | Ngưỡng 70/100 hoặc 90/100 tùy ngành; tuổi; ngoại lệ quốc tịch | 10/01–20/02 hằng năm |
| `scholarship_7_twente.txt` | Thạc sĩ | (IELTS tổng AND từng phần) OR TOEFL OR chứng chỉ khác OR diện miễn | 01/04/2027 |
| `scholarship_8_commonwealth.txt` | Thạc sĩ | Hạng 2:1 OR (2:2 AND bằng sau đại học); quốc tịch OR tị nạn | 10/12/2026, đã đóng |
| `scholarship_9_fulbright_vn.txt` | Thạc sĩ | Một trong bốn chứng chỉ tiếng Anh; loại trừ ngành; 2 năm kinh nghiệm | 15/04/2026, đã qua |
| `scholarship_x10_eiffel.txt` | Tiến sĩ | Bảy lĩnh vực; suất 12/18 tháng OR (36 tháng AND chưa học tại Pháp); hai quốc tịch | 06/01/2027 |

Eiffel dùng tiền tố `x10` vì code và test đọc file theo thứ tự tên; `scholarship_10_` sẽ đứng trước `scholarship_1_` và làm lệch thứ tự.

## Học bổng giả lập để có eligible

`eligible` nghĩa là **đủ điều kiện để được xét** theo bộ luật đã xác nhận đầy đủ. Nó không có nghĩa là đã được nhận hoặc chắc chắn được nhận học bổng; việc xét chọn do đơn vị cấp quyết định.

`scholarship_x11_demo.txt` là học bổng **không có thật**, được soạn để kiểm tra nhánh `eligible`. Đây là học bổng duy nhất có `coverage_complete: true`, vì tài liệu chỉ có năm điều kiện và cả năm đều có luật tự động: thạc sĩ, toàn thời gian, GPA từ 3.0/4.0, IELTS từ 6.5 và nộp chậm nhất 31/03/2027.

Với ngày đánh giá 20/12/2026, dự kiến S01, S17 và S21 là `eligible`. S03 đạt các điều kiện học tập nhưng mới lên kế hoạch nộp nên vẫn là `needs_review`. `submitted_at` của học bổng này phải ghi dạng `YYYY-MM-DD`.

LLM phải chép đúng nguyên văn mọi câu trích thì cặp mới được `eligible`. Lần chạy 20/12/2026 lúc 12:52, LLM chép “mọi quốc tịch” thành “mọi quốc gia” nên cả 14 cặp đúng bậc học còn lại bị giữ ở `source_unverified`. Đó là chốt chặn hoạt động đúng; câu trong tài liệu giả lập đã được đổi thành “mọi quốc gia”. Muốn có kết quả ổn định, chạy engine trên bản trích xuất mẫu, không gọi LLM.

Mười học bổng thật giữ `coverage_complete: false`. Chỉ đổi thành true khi có người đọc đủ quy định chính thức và xác nhận mọi điều kiện đã có luật. Ngoài ra, hạn nộp của chúng vẫn là luật thủ công nên cần được xác minh và chuyển sang luật tự động thì mới có thể ra `eligible`.

Không tính các cặp của học bổng này khi báo cáo kết quả về học bổng thật.

## Cần người rà soát

- **Fulbright:** trang của Đại sứ quán không truy cập được. Dữ liệu lấy từ thông báo của Phái đoàn Hoa Kỳ do Trường ĐH Khoa học Tự nhiên, ĐHQG-HCM đăng lại.
- **Eiffel:** trang Campus France chỉ nêu tuổi và hạn. Quy định về quốc tịch, lần nộp đầu và người đang ở Pháp lấy từ trang Đại học Paris-Saclay; trang này ghi mốc sinh sau 31/03/1991 thay vì “không quá 35 tuổi”.
- **Commonwealth:** CSC ghi hạn 10/12/2026, một số trường đăng 08/12/2026. Dataset dùng ngày của CSC.
- **Twente:** TOEFL iBT cho kỳ 09/2027 là 100, khác mức 90 của kỳ 02/2027. Danh sách nước chưa được chép vào tài liệu nên luật đó là manual.
- **Türkiye:** nguồn không ghi năm của đợt nhận đơn.

Tài liệu `.txt` là bản tóm tắt tiếng Việt, không phải bản chụp nguyên văn trang gốc. `coverage_complete` vẫn là false cho cả 10 học bổng thật, nên chưa cặp nào của chúng có thể eligible.

## Thay đổi ngoài dữ liệu

- `src/scholarship_extractor/validation.py`: thêm các mệnh đề nguồn của 5 học bổng mới vào bảng đối chiếu và kiểm tra thang GPA. Nếu không, mọi luật mới sẽ dừng ở `semantic_unverified`.
- Các test ghi cứng số lượng 5 học bổng, 50 cặp được cập nhật thành 10 và 280.

## Nhãn phụ cho needs_review

Ba trạng thái `eligible`, `ineligible`, `needs_review` không đổi. Mỗi kết quả `needs_review` có thêm `review_summary`; hai trạng thái kia để null.

| `stage` | Ý nghĩa |
|---|---|
| `conditions_met_pending_deadline` | Đạt các điều kiện đã kiểm tra, chỉ còn chờ xác minh hạn nộp |
| `awaiting_reviewer` | Đủ dữ liệu hồ sơ, chờ người đánh giá luật thủ công |
| `needs_profile_data` | Thiếu dữ liệu hoặc dữ liệu chưa so sánh được, ví dụ khác thang GPA |
| `profile_data_invalid` | Dữ liệu sai hoặc mâu thuẫn |
| `source_unverified` | Nguồn hoặc bằng chứng của luật cần xác minh |

`submission_state` mô tả riêng lịch nộp: `submitted`, `partly_submitted`, `not_submitted`, `missing`, `invalid`, `not_applicable`. `submitted` chỉ là lời khai, không chứng minh nộp đúng hạn. Báo cáo có thêm `review_breakdown` đếm số cặp theo `stage`.

`conditions_met_pending_deadline` không phải `eligible`: `coverage_complete` vẫn là false nên bộ luật có thể còn thiếu điều kiện.

## Cảnh báo đã qua hạn

`review_summary.deadline_alerts` liệt kê các mốc có ngày đóng nhỏ hơn ngày đánh giá mà hồ sơ chưa có thông tin đã nộp. Cảnh báo không đổi trạng thái, không đánh trượt và không có ở kết quả `ineligible`. Việc tương ứng trong checklist đổi thành `confirm_past_deadline`.

- Ngày đánh giá mặc định là hôm nay, đổi bằng `--as-of YYYY-MM-DD`, và được lưu ở `as_of_date`.
- So theo ngày lịch; đúng ngày đóng chưa tính là đã qua hạn. Chưa xét giờ và múi giờ.
- Mốc không ghi năm (Türkiye) không được cảnh báo.
- `deadline_alert_pairs` đếm số cặp có cảnh báo.
- Ngày đã nộp muộn hơn hạn chưa được phát hiện; luật hạn vẫn cần người xác minh.

## Checklist gọn hơn

Việc bổ sung dữ liệu, lập kế hoạch nộp và đánh giá minh chứng cá nhân chỉ xuất hiện khi còn ảnh hưởng đến kết quả của cặp đó. Cặp đã trượt, hoặc nhóm OR đã có nhánh đạt, không còn các việc này. Việc sửa dữ liệu sai vẫn luôn được giữ. Danh sách trường còn thiếu đầy đủ vẫn nằm ở `profile_progress.fields`.

Cảnh báo qua hạn và checklist mới được thêm mà **chưa chạy code hoặc test**.

## Kết quả trước khi thêm nhãn phụ

Kết quả chạy cục bộ trên bản trích xuất mẫu: 280 cặp, 189 ineligible, 91 needs_review, 0 eligible. 50 cặp cũ không đổi trạng thái. Không gọi LLM; các file trong `data/processed/` chưa được tạo lại.
