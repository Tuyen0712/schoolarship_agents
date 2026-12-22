# Hồ sơ sinh viên giả lập

`students_mock_data.json` chứa 28 hồ sơ, tất cả có `data_origin: synthetic`. Tên, điểm, ngày nộp và lịch sử học tập đều được đặt ra để kiểm thử; không dùng để tư vấn cho người thật. Dữ liệu cố định, không sinh ngẫu nhiên.

Kỳ vọng của từng hồ sơ nằm ở `data/evaluation/dataset_cases.json` và được kiểm tra bằng `tests/test_dataset_cases.py`.

## Mỗi hồ sơ kiểm tra điều gì

| ID | Bậc đích | Quốc tịch | Dữ liệu | Hành vi chính |
|---|---|---|---|---|
| S01 | master | Việt Nam | `complete` | Hồ sơ đầy đủ, có mốc đã nộp và mốc đang lên kế hoạch; vẫn cần rà soát vì hạn nộp phải đối chiếu thủ công. |
| S02 | bachelor | Việt Nam | `complete` | Lịch dự định không phải đã nộp; GPA thang 4 không tự quy đổi sang thang 100; đạt nhánh sắp tốt nghiệp. |
| S03 | master | Việt Nam | `complete` | Không thuộc diện học phí nên trượt KTH; đúng 2 năm kinh nghiệm thì đạt ngưỡng Fulbright. |
| S04 | phd | Việt Nam | `complete` | Bậc tiến sĩ có học bổng phù hợp; suất 36 tháng hợp lệ khi chưa học tại Pháp. |
| S05 | bachelor | Việt Nam | `complete` | Hai sự kiện của cùng học bổng có trạng thái riêng; học bán thời gian trượt NUS. |
| S06 | master | Pháp | `incomplete` | Công dân EU trượt điều kiện quốc tịch; leadership còn thiếu. |
| S07 | bachelor | Việt Nam | `contradictory` | Trạng thái planned nhưng lại có submitted_at: báo value_mismatch, không coi là đã nộp. |
| S08 | master | Việt Nam | `incomplete` | Giá trị null là chưa biết, không phải false; không bị loại vì thiếu dữ liệu. |
| S09 | bachelor | Việt Nam | `incomplete` | Khai đã nộp nhưng thiếu ngày nộp: báo missing, không lấy ngày khác thay thế. |
| S10 | phd | Việt Nam | `invalid` | Ngày nộp không tồn tại trên lịch (31/11): báo invalid_date, không đánh trượt. |
| S11 | bachelor | Việt Nam | `complete` | Đúng ngưỡng 70/100 và đúng 20 tuổi đều đạt; đi theo nhánh ngành thường. |
| S12 | bachelor | Indonesia | `complete` | Ngành Y dùng ngưỡng 90/100: 85 điểm trượt dù vượt ngưỡng 70 của ngành thường. |
| S13 | bachelor | Lào | `complete` | GPA thang 10 so với ngưỡng thang 100: chưa kết luận, không tự nhân hệ số. |
| S14 | bachelor | Thổ Nhĩ Kỳ | `complete` | Ngoại lệ quốc tịch của nước cấp học bổng (not_equals). |
| S15 | master | Ấn Độ | `complete` | Hạng 2:2 kèm bằng sau đại học: đạt nhờ nhánh thay thế lồng AND trong OR. |
| S16 | master | Nigeria | `complete` | Hạng 2:2 nhưng không có bằng sau đại học: cả hai nhánh bằng cấp đều trượt. |
| S17 | master | Syria | `complete` | Quốc tịch ngoài danh sách nhưng có quy chế tị nạn do nước trong danh sách cấp: đạt nhánh thay thế. |
| S18 | master | Việt Nam | `incomplete` | Thiếu IELTS nhưng Duolingo 115 đạt: một nhánh OR đạt là đủ. |
| S19 | master | Việt Nam | `incomplete` | IELTS trượt, các chứng chỉ thay thế chưa khai: OR giữ unknown, không kết luận trượt. |
| S20 | master | Việt Nam | `complete` | Mọi điều kiện khác đạt, chỉ trượt vì ngành bị loại trừ (not_in). |
| S21 | master | Thái Lan | `complete` | IELTS tổng đạt nhưng điểm thành phần trượt, mọi nhánh khác cũng trượt: OR trượt. |
| S22 | master | New Zealand | `incomplete` | Không có chứng chỉ nhưng thuộc diện miễn tiếng Anh: đạt nhánh ngoại lệ. |
| S23 | phd | Maroc | `complete` | Suất 36 tháng không dành cho người đã học tại Pháp: cả hai nhánh thời lượng trượt. |
| S24 | phd | Canada | `complete` | citizenship ghi Canada nhưng có thêm quốc tịch Pháp: ngoại lệ hai quốc tịch gây trượt. |
| S25 | phd | Brazil | `complete` | Đúng 35 tuổi và suất 12 tháng: đang học tại Pháp vẫn đạt. |
| S26 | master | Đức | `contradictory` | Quốc tịch Đức nhưng khai ngoài EU: báo value_mismatch và giữ điều kiện quốc tịch ở unknown. |
| S27 | master | Việt Nam | `invalid` | Nhiều lỗi nhập liệu cùng lúc: báo đúng từng trường và không biến lỗi dữ liệu thành trượt. |
| S28 | master | chưa khai | `incomplete` | Hồ sơ gần như trống: chỉ kết luận được bậc học, phần còn lại là thiếu dữ liệu. |

Cột Dữ liệu: `complete` là đủ cho tình huống cần kiểm tra, `incomplete` là thiếu có chủ đích, `contradictory` là mâu thuẫn, `invalid` là sai giá trị hoặc định dạng. Mọi hồ sơ vẫn đúng schema; trường hợp sai schema và thiếu `target_degree` nằm ở `invalid_payload_cases` trong file kỳ vọng để không làm hỏng cả lượt chạy Recommendation Agent.

## Lịch nộp

`applications.<mã học bổng>.<mã mốc>` gồm `status`, `submitted_at`, `planned_submission_at`:

- `not_started`: chưa bắt đầu, hai ngày đều null.
- `planned`: đang lên kế hoạch, chỉ có `planned_submission_at`.
- `submitted`: đã nộp, chỉ có `submitted_at`.
- `null`: chưa khai. Một mốc không xuất hiện trong hồ sơ cũng được hiểu là chưa khai.

Ngày được đặt quanh mốc 20/12/2026. S07, S09, S10 và S27 cố ý vi phạm các quy ước này.

## Quy ước trường

- `target_degree` là bậc muốn ứng tuyển; `current_degree` là trình độ hiện tại. Không dùng trường này thay trường kia.
- GPA giữ nguyên thang đã khai (4, 5, 10, 20 hoặc 100); engine không quy đổi.
- `facts`: null hoặc vắng mặt là chưa biết, khác với false.
- `facts.age`: tuổi tròn năm.
- `facts.program_field`: mã ngành dự tuyển. Mã có luật dùng: `medicine`, `dentistry`, `pharmacy`, `nursing`.
- `facts.uk_degree_class`: `first`, `upper_second`, `lower_second`, `third`.
- `facts.eiffel_field`: một trong bảy mã lĩnh vực trong luật `field_scope` của Eiffel.
- `facts.ielts_min_section`, `facts.toefl_ibt_min_section`: điểm thấp nhất trong bốn phần. `facts.toefl_ibt` dùng thang 0–120.

## Giới hạn đã biết

Validation chỉ đối chiếu chéo quốc tịch với hai cờ `outside_eu_eea`, `outside_eu_eea_efta`, và chỉ theo một chiều: quốc tịch được nhận diện thuộc khối nhưng cờ khai là ngoài khối. Tên nước không có trong danh sách không bị suy đoán.

Các cặp khác chưa được đối chiếu, ví dụ `work_experience: false` với `work_hours: 4000` (S26), hoặc quốc tịch Pháp với diện đóng học phí ở Thụy Điển (S06).
