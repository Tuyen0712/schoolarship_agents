# So sánh cấu hình

Model: gemini/gemini-3.5-flash-lite. Số lượt: 3. Các cấu hình sau bắt đầu từ chính kết quả của cấu hình trước, nên thời gian, token và số lần gọi là số cộng dồn.

| Tiêu chí | single_agent | python_feedback | critic |
|---|---|---|---|
| Evidence Grounding | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Rule Completeness (đúng hoàn toàn) | 88.8% ± 3.2 | 89.1% ± 3.7 | 93.3% ± 2.4 |
| Rule Detection (có nhận ra điều kiện) | 91.9% ± 3.2 | 92.3% ± 3.7 | 95.1% ± 3.0 |
| Rule Precision | 94.0% ± 1.4 | 94.0% ± 1.4 | 93.3% ± 0.5 |
| Rule F1 | 91.3% ± 2.3 | 91.5% ± 2.6 | 93.3% ± 1.2 |
| Đúng toán tử | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Đúng toán tử và giá trị | 99.2% ± 0.7 | 99.2% ± 0.7 | 99.2% ± 0.7 |
| Logic Accuracy (nhóm OR) | 66.7% ± 8.2 | 66.7% ± 8.2 | 81.0% ± 8.2 |
| Eligibility Accuracy (đúng bậc học) | 94.7% ± 3.5 | 94.7% ± 3.5 | 98.3% ± 0.8 |
| Eligibility Accuracy (mọi cặp) | 97.7% ± 1.5 | 97.7% ± 1.5 | 99.3% ± 0.4 |
| Eligibility Macro-F1 (đúng bậc học) | 91.3% ± 5.0 | 91.5% ± 4.7 | 94.5% ± 3.3 |
| Giữ đúng needs_review | 94.0% ± 4.3 | 94.0% ± 4.3 | 100.0% ± 0.0 |
| needs_review không cần thiết | 0.0% ± 0.0 | 0.0% ± 0.0 | 0.9% ± 1.6 |
| Kết luận đủ nhưng sai (cặp) | 2.3 ± 1.2 | 2.7 ± 1.5 | 1.0 ± 1.0 |
| Kết luận trượt nhưng sai (cặp) | 4.0 ± 3.5 | 3.7 ± 2.9 | 0.7 ± 1.2 |
| Tài liệu LLM trả kết quả hỏng | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Giây mỗi tài liệu, không tính chờ | 4.5 ± 0.2 | 7.0 ± 0.6 | 18.5 ± 1.4 |
| Số lần gọi LLM có trả lời mỗi lượt | 10.0 ± 0.0 | 15.0 ± 1.0 | 53.7 ± 2.1 |
| Token mỗi lượt | 44858.0 ± 667.3 | 77433.7 ± 5325.2 | 258277.7 ± 8861.1 |
| Số lần gọi lại do 429/503 | 0.3 ± 0.6 | 0.3 ± 0.6 | 1.7 ± 1.2 |

## Mỗi bước sửa được gì và làm hỏng gì, cộng qua mọi lượt

| Bước | Lỗi đã sửa | Lỗi mới | Cặp xét sửa đúng | Cặp xét bị làm sai |
|---|---|---|---|---|
| single_agent → python_feedback | 2 | 1 | 1 | 1 |
| python_feedback → critic | 15 | 10 | 16 | 3 |

## Vòng phản hồi kết thúc thế nào

- python_feedback: approved 19, unchanged 11
- critic: approved 21, max_rounds 7, revision_rejected 2

## Trao đổi giữa các agent, cộng qua mọi lượt

| Thư mục | Nguồn góp ý | Số góp ý | Extractor đồng ý | Extractor từ chối | Đã xong | Critic rút lại | Đã sửa, chưa kiểm lại | Cần người xem |
|---|---|---|---|---|---|---|---|---|
| python_feedback_20261220_150459 | python | 29 | 2 | 27 | 1 | 0 | 0 | 0 |
| critic_20261220_153121 | critic | 28 | 25 | 3 | 15 | 3 | 7 | 3 |
| critic_20261220_153121 | audit | 13 | 2 | 11 | 2 | 8 | 0 | 3 |

`audit` là mâu thuẫn Python tìm thấy trong bảng đối chiếu của Critic. Nhắc câu chưa trích dẫn (`python`) không có kết luận cuối.

## Lỗi lan truyền và trả lời hời hợt: critic, cộng qua mọi lượt

| Số đo | Số lần |
|---|---|
| Lỗi lan truyền: lỗi mới nhưng Critic vẫn duyệt | 2 |
| Lỗi lan truyền: điều kiện còn thiếu dù góp ý đúng chỗ đã bị rút lại | 0 |
| Lỗi lan truyền: cặp xét sai ở học bổng Critic đã duyệt | 1 |
| Hời hợt: câu Critic bỏ qua khi đọc lần đầu | 0 |
| Hời hợt: câu có 'hoặc' phải đọc lại | 21 |
| Hời hợt: điều kiện Critic quên đối chiếu | 0 |
| Hời hợt: Extractor không trả lời | 0 |
| Hời hợt: từ chối không có trích dẫn thật | 0 |
| Hời hợt: nói đã sửa nhưng bộ luật không đổi | 3 |
| Python không cho Critic đóng góp ý | 0 |
| Luật bị đổi ngoài góp ý | 1 |

## Chi tiết

| Bước | Kết quả | Lượt | Tài liệu | Loại | Điều kiện |
|---|---|---|---|---|---|
| single_agent → python_feedback | đã sửa | 2 | scholarship_1_nus.txt | đáp án | nus_application |
| single_agent → python_feedback | đã sửa | 3 | scholarship_6_turkiye.txt | orphan_rule | Luật bắt buộc không nằm trong cây; được coi là điều kiện AND. |
| single_agent → python_feedback | lỗi mới | 3 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR không có trong đáp án: general_gpa, health_gpa |
| python_feedback → critic | đã sửa | 1 | scholarship_3_sisgp.txt | đáp án | work_hours |
| python_feedback → critic | đã sửa | 1 | scholarship_6_turkiye.txt | đáp án | graduating_before_august |
| python_feedback → critic | đã sửa | 1 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| python_feedback → critic | đã sửa | 1 | scholarship_7_twente.txt | đáp án | country_list |
| python_feedback → critic | đã sửa | 1 | scholarship_x10_eiffel.txt | đáp án | long_award |
| python_feedback → critic | đã sửa | 1 | scholarship_x10_eiffel.txt | đáp án | not_enrolled_in_france |
| python_feedback → critic | đã sửa | 2 | scholarship_3_sisgp.txt | đáp án | work_hours |
| python_feedback → critic | đã sửa | 2 | scholarship_6_turkiye.txt | đáp án | graduating_before_august |
| python_feedback → critic | đã sửa | 2 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| python_feedback → critic | đã sửa | 3 | scholarship_3_sisgp.txt | đáp án | citizenship |
| python_feedback → critic | đã sửa | 3 | scholarship_3_sisgp.txt | đáp án | prior_si_exclusion |
| python_feedback → critic | đã sửa | 3 | scholarship_3_sisgp.txt | đáp án | work_hours |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | đáp án | graduating_before_august |
| python_feedback → critic | đã sửa | 3 | scholarship_6_turkiye.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| python_feedback → critic | đã sửa | 3 | scholarship_7_twente.txt | đáp án | country_list |
| python_feedback → critic | lỗi mới | 1 | scholarship_8_commonwealth.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 1 | scholarship_8_commonwealth.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, uk_government_exclusion |
| python_feedback → critic | lỗi mới | 1 | scholarship_x10_eiffel.txt | extra_rule | studied_in_host_country |
| python_feedback → critic | lỗi mới | 2 | scholarship_7_twente.txt | extra_rule | available_at_start |
| python_feedback → critic | lỗi mới | 2 | scholarship_8_commonwealth.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 2 | scholarship_8_commonwealth.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 2 | scholarship_8_commonwealth.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, uk_government_exclusion |
| python_feedback → critic | lỗi mới | 3 | scholarship_7_twente.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 3 | scholarship_8_commonwealth.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 3 | scholarship_8_commonwealth.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, uk_government_exclusion |
