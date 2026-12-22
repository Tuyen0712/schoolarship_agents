# Kết quả: single_agent

Model: gemini/gemini-3.5-flash-lite. Số lượt: 3.

Quyết định được tính theo tài liệu đã cung cấp, không xét hạn nộp. Đáp án là bộ luật viết tay, cần được rà soát độc lập trước khi dùng trong báo cáo.

| Tiêu chí | Tổng | simple | medium | complex |
|---|---|---|---|---|
| Evidence Grounding | 99.7% ± 0.5 | 100.0% ± 0.0 | 100.0% ± 0.0 | 99.3% ± 1.2 |
| Rule Completeness (đúng hoàn toàn) | 90.5% ± 2.8 | 95.5% ± 0.0 | 94.2% ± 6.6 | 86.7% ± 2.3 |
| Rule Detection (có nhận ra điều kiện) | 93.3% ± 1.6 | 95.5% ± 0.0 | 94.2% ± 6.6 | 92.0% ± 0.0 |
| Rule Precision | 95.2% ± 3.5 | 97.0% ± 2.6 | 98.4% ± 2.8 | 92.9% ± 4.7 |
| Rule F1 | 92.8% ± 3.1 | 96.2% ± 1.3 | 96.2% ± 4.7 | 89.7% ± 3.4 |
| Đúng toán tử | 97.4% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 95.3% ± 0.0 |
| Đúng toán tử và giá trị | 96.6% ± 1.5 | 100.0% ± 0.0 | 100.0% ± 0.0 | 93.8% ± 2.7 |
| Logic Accuracy (nhóm OR) | 71.4% ± 0.0 | không đo được | 100.0% ± 0.0 | 66.7% ± 0.0 |
| Eligibility Accuracy (đúng bậc học) | 97.5% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 93.0% ± 0.0 |
| Eligibility Accuracy (mọi cặp) | 98.9% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 97.3% ± 0.0 |
| Eligibility Macro-F1 (đúng bậc học) | 95.8% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 88.5% ± 0.0 |
| Giữ đúng needs_review | 98.8% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 96.8% ± 0.0 |
| needs_review không cần thiết | 2.8% ± 0.0 | 0.0% ± 0.0 | 0.0% ± 0.0 | 8.3% ± 0.0 |
| Kết luận đủ nhưng sai (cặp) | 1.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.0 ± 0.0 |
| Kết luận trượt nhưng sai (cặp) | 1.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.0 ± 0.0 |
| Tài liệu LLM trả kết quả hỏng | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Giây mỗi tài liệu, không tính chờ | 4.7 ± 0.2 | 3.9 ± 0.4 | 5.1 ± 0.5 | 5.4 ± 0.5 |
| Số lần gọi LLM có trả lời mỗi lượt | 10.0 ± 0.0 | 4.0 ± 0.0 | 2.0 ± 0.0 | 4.0 ± 0.0 |
| Token mỗi lượt | 44423.7 ± 195.8 | 15736.7 ± 87.6 | 9216.0 ± 247.4 | 19471.0 ± 195.6 |
| Số lần gọi lại do 429/503 | 3.0 ± 3.0 | 1.3 ± 1.2 | 1.3 ± 1.5 | 0.3 ± 0.6 |

## Theo từng học bổng, cộng qua mọi lượt

| Học bổng | Mức | Số lần trích | Completeness | Precision | Nhóm OR đúng |
|---|---|---|---|---|---|
| scholarship_1_nus.txt | simple | 3 | 100.0% | 100.0% | không có |
| scholarship_2_kth.txt | simple | 3 | 83.3% | 100.0% | không có |
| scholarship_3_sisgp.txt | medium | 3 | 88.9% | 97.0% | không có |
| scholarship_4_chalmers.txt | simple | 3 | 100.0% | 100.0% | không có |
| scholarship_5_oxford.txt | simple | 3 | 100.0% | 91.3% | không có |
| scholarship_6_turkiye.txt | complex | 3 | 84.9% | 93.3% | 3/6 |
| scholarship_7_twente.txt | complex | 3 | 100.0% | 96.2% | 3/3 |
| scholarship_8_commonwealth.txt | complex | 3 | 84.6% | 84.6% | 6/6 |
| scholarship_9_fulbright_vn.txt | medium | 3 | 100.0% | 100.0% | 3/3 |
| scholarship_x10_eiffel.txt | complex | 3 | 66.7% | 100.0% | 0/3 |

## Loại lỗi, cộng qua mọi lượt

| Loại lỗi | Số lỗi | Python phát hiện được | Cần kiểm tra ngữ nghĩa |
|---|---|---|---|
| missing_rule | 18 | 8 | 10 |
| wrong_logic | 7 | 0 | 7 |
| wrong_operator | 6 | 0 | 6 |
| extra_rule | 3 | 0 | 3 |
| wrong_condition_type | 3 | 0 | 3 |
| wrong_value | 2 | 0 | 2 |
| invalid_rule | 1 | 1 | 0 |
| ungrounded_quote | 1 | 1 | 0 |

Tổng: 10 lỗi Python phát hiện được, 31 lỗi cần kiểm tra ngữ nghĩa.

Kiểm tra câu chưa được trích dẫn đưa ra 27 cảnh báo, trong đó 6 cảnh báo chỉ đúng chỗ có điều kiện bị sót.

## Chi tiết lỗi

| Lượt | Tài liệu | Loại | Luật đáp án | Luật trích | Python thấy | Chi tiết |
|---|---|---|---|---|---|---|
| 1 | scholarship_1_nus.txt | invalid_rule |  | r9 | có | gpa minimum ['3.50'] |
| 1 | scholarship_2_kth.txt | missing_rule | eligible_program |  | không | program_in_eligible_list |
| 1 | scholarship_3_sisgp.txt | missing_rule | residence_exclusion |  | không | lived_in_host_country |
| 1 | scholarship_3_sisgp.txt | missing_rule | study_exclusion |  | không | studied_in_host_country |
| 1 | scholarship_3_sisgp.txt | missing_rule | prior_si_exclusion |  | không | previous_award_of_provider |
| 1 | scholarship_3_sisgp.txt | extra_rule |  | r10 | không | other |
| 1 | scholarship_5_oxford.txt | wrong_condition_type |  | r5 | không | academic_merit thuộc loại selection, không phải bắt buộc |
| 1 | scholarship_6_turkiye.txt | missing_rule | graduating_before_august |  | không | graduates_within_allowed_time |
| 1 | scholarship_6_turkiye.txt | wrong_value | general_field | r7 | không | đáp án program_field not_in dentistry, medicine, pharmacy; trích program_field not_in dentistry, medicine, nursing, pharmacy, public_health |
| 1 | scholarship_6_turkiye.txt | wrong_value | health_field | r9 | không | đáp án program_field in dentistry, medicine, pharmacy; trích program_field in dentistry, medicine, nursing, pharmacy, public_health |
| 1 | scholarship_6_turkiye.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| 1 | scholarship_7_twente.txt | extra_rule |  | rule_class_rank_top_percent_2 | không | class_rank_top_percent |
| 1 | scholarship_7_twente.txt | extra_rule |  | rule_program_in_eligible_list | không | program_in_eligible_list |
| 1 | scholarship_7_twente.txt | wrong_logic |  |  | không | Nhóm OR không có trong đáp án: class_rank, extra:rule_class_rank_top_percent_2 |
| 1 | scholarship_8_commonwealth.txt | wrong_operator | citizenship | rule_citizenship | không | đáp án citizenship in bangladesh, belize, botswana, dominica, eswatini, fiji, gabon, gambia, ghana, grenada, guyana, jamaica, kenya, kiribati,; trích citizenship manual |
| 1 | scholarship_8_commonwealth.txt | wrong_operator | permanent_residence | rule_residence | không | đáp án permanent_residence_country in bangladesh, belize, botswana, dominica, eswatini, fiji, gabon, gambia, ghana, grenada, guyana, jamaica, kenya, kiribati,; trích permanent_residence_country manual |
| 1 | scholarship_x10_eiffel.txt | missing_rule | short_award |  | có | award_duration_months |
| 1 | scholarship_x10_eiffel.txt | missing_rule | long_award |  | có | award_duration_months |
| 1 | scholarship_x10_eiffel.txt | missing_rule | not_enrolled_in_france |  | có | enrolled_in_host_country |
| 1 | scholarship_x10_eiffel.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: long_award, not_enrolled_in_france, short_award |
| 2 | scholarship_2_kth.txt | missing_rule | eligible_program |  | không | program_in_eligible_list |
| 2 | scholarship_5_oxford.txt | wrong_condition_type |  | rule_academic_merit | không | academic_merit thuộc loại selection, không phải bắt buộc |
| 2 | scholarship_6_turkiye.txt | missing_rule | graduating_before_august |  | không | graduates_within_allowed_time |
| 2 | scholarship_6_turkiye.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| 2 | scholarship_8_commonwealth.txt | ungrounded_quote |  | rule_residence | có | đồng thời thường trú tại một nước dalam danh sách. |
| 2 | scholarship_8_commonwealth.txt | wrong_operator | citizenship | rule_citizenship | không | đáp án citizenship in bangladesh, belize, botswana, dominica, eswatini, fiji, gabon, gambia, ghana, grenada, guyana, jamaica, kenya, kiribati,; trích citizenship manual |
| 2 | scholarship_8_commonwealth.txt | wrong_operator | permanent_residence | rule_residence | không | đáp án permanent_residence_country in bangladesh, belize, botswana, dominica, eswatini, fiji, gabon, gambia, ghana, grenada, guyana, jamaica, kenya, kiribati,; trích permanent_residence_country manual |
| 2 | scholarship_x10_eiffel.txt | missing_rule | short_award |  | có | award_duration_months |
| 2 | scholarship_x10_eiffel.txt | missing_rule | long_award |  | có | award_duration_months |
| 2 | scholarship_x10_eiffel.txt | wrong_condition_type | not_enrolled_in_france | rule_preference_overseas | không | Điều kiện bắt buộc bị ghi là preference |
| 2 | scholarship_x10_eiffel.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: long_award, not_enrolled_in_france, short_award |
| 3 | scholarship_2_kth.txt | missing_rule | eligible_program |  | không | program_in_eligible_list |
| 3 | scholarship_3_sisgp.txt | missing_rule | study_exclusion |  | không | studied_in_host_country |
| 3 | scholarship_6_turkiye.txt | missing_rule | graduating_before_august |  | không | graduates_within_allowed_time |
| 3 | scholarship_6_turkiye.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| 3 | scholarship_8_commonwealth.txt | wrong_operator | citizenship | rule_citizenship | không | đáp án citizenship in bangladesh, belize, botswana, dominica, eswatini, fiji, gabon, gambia, ghana, grenada, guyana, jamaica, kenya, kiribati,; trích citizenship manual |
| 3 | scholarship_8_commonwealth.txt | wrong_operator | permanent_residence | rule_residence | không | đáp án permanent_residence_country in bangladesh, belize, botswana, dominica, eswatini, fiji, gabon, gambia, ghana, grenada, guyana, jamaica, kenya, kiribati,; trích permanent_residence_country manual |
| 3 | scholarship_x10_eiffel.txt | missing_rule | short_award |  | có | award_duration_months |
| 3 | scholarship_x10_eiffel.txt | missing_rule | long_award |  | có | award_duration_months |
| 3 | scholarship_x10_eiffel.txt | missing_rule | not_enrolled_in_france |  | có | enrolled_in_host_country |
| 3 | scholarship_x10_eiffel.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: long_award, not_enrolled_in_france, short_award |
