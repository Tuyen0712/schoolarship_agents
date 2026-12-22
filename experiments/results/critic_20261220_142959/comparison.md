# So sánh cấu hình

Model: gemini/gemini-3.5-flash-lite. Số lượt: 3. Các cấu hình sau bắt đầu từ chính kết quả của cấu hình trước, nên thời gian, token và số lần gọi là số cộng dồn.

| Tiêu chí | single_agent | python_feedback | critic |
|---|---|---|---|
| Evidence Grounding | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Rule Completeness (đúng hoàn toàn) | 84.6% ± 1.2 | 84.9% ± 0.6 | 89.8% ± 2.4 |
| Rule Detection (có nhận ra điều kiện) | 88.8% ± 1.2 | 89.1% ± 0.6 | 93.3% ± 2.2 |
| Rule Precision | 92.0% ± 1.8 | 92.0% ± 1.8 | 92.4% ± 2.1 |
| Rule F1 | 88.1% ± 0.1 | 88.3% ± 0.5 | 91.1% ± 2.2 |
| Đúng toán tử | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Đúng toán tử và giá trị | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Logic Accuracy (nhóm OR) | 57.1% ± 0.0 | 57.1% ± 0.0 | 71.4% ± 0.0 |
| Eligibility Accuracy (đúng bậc học) | 88.2% ± 0.9 | 88.8% ± 0.5 | 92.4% ± 1.7 |
| Eligibility Accuracy (mọi cặp) | 95.0% ± 0.4 | 95.2% ± 0.2 | 96.8% ± 0.7 |
| Eligibility Macro-F1 (đúng bậc học) | 84.0% ± 1.7 | 85.2% ± 1.2 | 89.2% ± 3.2 |
| Giữ đúng needs_review | 85.5% ± 1.2 | 86.4% ± 0.7 | 91.2% ± 2.8 |
| needs_review không cần thiết | 0.0% ± 0.0 | 0.0% ± 0.0 | 1.8% ± 3.2 |
| Kết luận đủ nhưng sai (cặp) | 3.0 ± 1.0 | 2.7 ± 0.6 | 1.3 ± 0.6 |
| Kết luận trượt nhưng sai (cặp) | 11.0 ± 0.0 | 10.7 ± 0.6 | 7.0 ± 2.6 |
| Tài liệu LLM trả kết quả hỏng | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Giây mỗi tài liệu, không tính chờ | 4.1 ± 0.7 | 6.1 ± 0.9 | 12.7 ± 1.5 |
| Số lần gọi LLM có trả lời mỗi lượt | 10.0 ± 0.0 | 15.0 ± 1.0 | 32.7 ± 1.5 |
| Token mỗi lượt | 44494.3 ± 750.2 | 75252.0 ± 3656.4 | 168958.0 ± 6115.6 |
| Số lần gọi lại do 429/503 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |

## Mỗi bước sửa được gì và làm hỏng gì, cộng qua mọi lượt

| Bước | Lỗi đã sửa | Lỗi mới | Cặp xét sửa đúng | Cặp xét bị làm sai |
|---|---|---|---|---|
| single_agent → python_feedback | 7 | 1 | 3 | 1 |
| python_feedback → critic | 20 | 3 | 16 | 3 |

## Vòng phản hồi kết thúc thế nào

- python_feedback: approved 23, unchanged 5, revision_rejected 2
- critic: approved 25, max_rounds 4, unchanged 1

## Chi tiết

| Bước | Kết quả | Lượt | Tài liệu | Loại | Điều kiện |
|---|---|---|---|---|---|
| single_agent → python_feedback | đã sửa | 1 | scholarship_1_nus.txt | invented_scale | Tài liệu không nêu thang điểm 4 |
| single_agent → python_feedback | đã sửa | 1 | scholarship_6_turkiye.txt | orphan_rule | Luật bắt buộc không nằm trong cây; được coi là điều kiện AND. |
| single_agent → python_feedback | đã sửa | 1 | scholarship_6_turkiye.txt | orphan_rule | Luật bắt buộc không nằm trong cây; được coi là điều kiện AND. |
| single_agent → python_feedback | đã sửa | 2 | scholarship_6_turkiye.txt | orphan_rule | Luật bắt buộc không nằm trong cây; được coi là điều kiện AND. |
| single_agent → python_feedback | đã sửa | 3 | scholarship_6_turkiye.txt | orphan_rule | Luật bắt buộc không nằm trong cây; được coi là điều kiện AND. |
| single_agent → python_feedback | đã sửa | 3 | scholarship_6_turkiye.txt | orphan_rule | Luật bắt buộc không nằm trong cây; được coi là điều kiện AND. |
| single_agent → python_feedback | đã sửa | 3 | scholarship_7_twente.txt | đáp án | country_list |
| single_agent → python_feedback | lỗi mới | 3 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR không có trong đáp án: general_gpa, health_gpa |
| python_feedback → critic | đã sửa | 1 | scholarship_6_turkiye.txt | đáp án | general_field |
| python_feedback → critic | đã sửa | 1 | scholarship_6_turkiye.txt | đáp án | health_field |
| python_feedback → critic | đã sửa | 1 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: general_field, general_gpa, health_field, health_gpa |
| python_feedback → critic | đã sửa | 1 | scholarship_7_twente.txt | đáp án | country_list |
| python_feedback → critic | đã sửa | 2 | scholarship_3_sisgp.txt | đáp án | citizenship |
| python_feedback → critic | đã sửa | 2 | scholarship_6_turkiye.txt | đáp án | general_field |
| python_feedback → critic | đã sửa | 2 | scholarship_6_turkiye.txt | đáp án | health_field |
| python_feedback → critic | đã sửa | 2 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: general_field, general_gpa, health_field, health_gpa |
| python_feedback → critic | đã sửa | 2 | scholarship_7_twente.txt | extra_rule | class_rank_top_percent |
| python_feedback → critic | đã sửa | 2 | scholarship_7_twente.txt | wrong_logic | Nhóm OR không có trong đáp án: class_rank, extra |
| python_feedback → critic | đã sửa | 3 | scholarship_3_sisgp.txt | đáp án | citizenship |
| python_feedback → critic | đã sửa | 3 | scholarship_3_sisgp.txt | đáp án | duration |
| python_feedback → critic | đã sửa | 3 | scholarship_3_sisgp.txt | đáp án | prior_si_exclusion |
| python_feedback → critic | đã sửa | 3 | scholarship_3_sisgp.txt | đáp án | residence_exclusion |
| python_feedback → critic | đã sửa | 3 | scholarship_3_sisgp.txt | đáp án | study_exclusion |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | đáp án | general_field |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | đáp án | health_field |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR không có trong đáp án: general_gpa, health_gpa |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: general_field, general_gpa, health_field, health_gpa |
| python_feedback → critic | đã sửa | 3 | scholarship_x10_eiffel.txt | đáp án | not_enrolled_in_france |
| python_feedback → critic | lỗi mới | 1 | scholarship_7_twente.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 2 | scholarship_7_twente.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 3 | scholarship_x10_eiffel.txt | extra_rule | studied_in_host_country |
