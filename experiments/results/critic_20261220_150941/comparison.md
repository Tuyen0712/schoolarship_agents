# So sánh cấu hình

Model: gemini/gemini-3.5-flash-lite. Số lượt: 3. Các cấu hình sau bắt đầu từ chính kết quả của cấu hình trước, nên thời gian, token và số lần gọi là số cộng dồn.

| Tiêu chí | single_agent | python_feedback | critic |
|---|---|---|---|
| Evidence Grounding | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Rule Completeness (đúng hoàn toàn) | 88.8% ± 3.2 | 89.1% ± 3.7 | 92.3% ± 2.6 |
| Rule Detection (có nhận ra điều kiện) | 91.9% ± 3.2 | 92.3% ± 3.7 | 94.7% ± 2.1 |
| Rule Precision | 94.0% ± 1.4 | 94.0% ± 1.4 | 94.3% ± 2.3 |
| Rule F1 | 91.3% ± 2.3 | 91.5% ± 2.6 | 93.3% ± 2.4 |
| Đúng toán tử | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Đúng toán tử và giá trị | 99.2% ± 0.7 | 99.2% ± 0.7 | 99.6% ± 0.7 |
| Logic Accuracy (nhóm OR) | 66.7% ± 8.2 | 66.7% ± 8.2 | 85.7% ± 0.0 |
| Eligibility Accuracy (đúng bậc học) | 94.7% ± 3.5 | 94.7% ± 3.5 | 97.2% ± 2.7 |
| Eligibility Accuracy (mọi cặp) | 97.7% ± 1.5 | 97.7% ± 1.5 | 98.8% ± 1.1 |
| Eligibility Macro-F1 (đúng bậc học) | 91.3% ± 5.0 | 91.5% ± 4.7 | 95.7% ± 2.4 |
| Giữ đúng needs_review | 94.0% ± 4.3 | 94.0% ± 4.3 | 97.2% ± 3.9 |
| needs_review không cần thiết | 0.0% ± 0.0 | 0.0% ± 0.0 | 0.0% ± 0.0 |
| Kết luận đủ nhưng sai (cặp) | 2.3 ± 1.2 | 2.7 ± 1.5 | 1.0 ± 0.0 |
| Kết luận trượt nhưng sai (cặp) | 4.0 ± 3.5 | 3.7 ± 2.9 | 2.3 ± 3.2 |
| Tài liệu LLM trả kết quả hỏng | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Giây mỗi tài liệu, không tính chờ | 4.5 ± 0.2 | 7.0 ± 0.6 | 14.9 ± 1.4 |
| Số lần gọi LLM có trả lời mỗi lượt | 10.0 ± 0.0 | 15.0 ± 1.0 | 37.0 ± 2.0 |
| Token mỗi lượt | 44858.0 ± 667.3 | 77433.7 ± 5325.2 | 207473.3 ± 7526.7 |
| Số lần gọi lại do 429/503 | 0.3 ± 0.6 | 0.3 ± 0.6 | 0.3 ± 0.6 |

## Mỗi bước sửa được gì và làm hỏng gì, cộng qua mọi lượt

| Bước | Lỗi đã sửa | Lỗi mới | Cặp xét sửa đúng | Cặp xét bị làm sai |
|---|---|---|---|---|
| single_agent → python_feedback | 2 | 1 | 1 | 1 |
| python_feedback → critic | 14 | 3 | 9 | 0 |

## Vòng phản hồi kết thúc thế nào

- python_feedback: approved 19, unchanged 11
- critic: approved 28, max_rounds 1, revision_rejected 1

## Trao đổi giữa các agent, cộng qua mọi lượt

| Thư mục | Nguồn góp ý | Số góp ý | Extractor đồng ý | Extractor từ chối | Đã xong | Critic rút lại | Đã sửa, chưa kiểm lại | Cần người xem |
|---|---|---|---|---|---|---|---|---|
| python_feedback_20261220_150459 | python | 29 | 2 | 27 | 1 | 0 | 0 | 0 |
| critic_20261220_150941 | critic | 19 | 15 | 4 | 13 | 4 | 1 | 1 |
| critic_20261220_150941 | audit | 19 | 1 | 18 | 1 | 18 | 0 | 0 |

`audit` là mâu thuẫn Python tìm thấy trong bảng đối chiếu của Critic. Nhắc câu chưa trích dẫn (`python`) không có kết luận cuối.

## Chi tiết

| Bước | Kết quả | Lượt | Tài liệu | Loại | Điều kiện |
|---|---|---|---|---|---|
| single_agent → python_feedback | đã sửa | 2 | scholarship_1_nus.txt | đáp án | nus_application |
| single_agent → python_feedback | đã sửa | 3 | scholarship_6_turkiye.txt | orphan_rule | Luật bắt buộc không nằm trong cây; được coi là điều kiện AND. |
| single_agent → python_feedback | lỗi mới | 3 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR không có trong đáp án: general_gpa, health_gpa |
| python_feedback → critic | đã sửa | 1 | scholarship_6_turkiye.txt | đáp án | general_field |
| python_feedback → critic | đã sửa | 1 | scholarship_6_turkiye.txt | đáp án | graduating_before_august |
| python_feedback → critic | đã sửa | 1 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| python_feedback → critic | đã sửa | 1 | scholarship_7_twente.txt | đáp án | country_list |
| python_feedback → critic | đã sửa | 2 | scholarship_3_sisgp.txt | đáp án | work_hours |
| python_feedback → critic | đã sửa | 2 | scholarship_6_turkiye.txt | đáp án | graduating_before_august |
| python_feedback → critic | đã sửa | 2 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | đáp án | general_field |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | đáp án | graduating_before_august |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | đáp án | health_field |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR không có trong đáp án: general_gpa, health_gpa |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: general_field, general_gpa, health_field, health_gpa |
| python_feedback → critic | đã sửa | 3 | scholarship_7_twente.txt | đáp án | country_list |
| python_feedback → critic | lỗi mới | 1 | scholarship_8_commonwealth.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 1 | scholarship_8_commonwealth.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, uk_government_exclusion |
| python_feedback → critic | lỗi mới | 3 | scholarship_7_twente.txt | extra_rule | other |
