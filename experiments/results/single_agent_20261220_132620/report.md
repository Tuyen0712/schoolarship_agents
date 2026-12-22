# Kết quả: single_agent

Model: gemini/gemini-3.5-flash-lite. Số lượt: 3.

Quyết định được tính theo tài liệu đã cung cấp, không xét hạn nộp. Đáp án là bộ luật viết tay, cần được rà soát độc lập trước khi dùng trong báo cáo.

| Tiêu chí | Tổng | simple | medium | complex |
|---|---|---|---|---|
| Evidence Grounding | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Rule Completeness (đúng hoàn toàn) | 48.4% ± 20.7 | 45.5% ± 16.4 | 53.6% ± 25.1 | 47.3% ± 32.1 |
| Rule Detection (có nhận ra điều kiện) | 49.5% ± 21.0 | 45.5% ± 16.4 | 55.1% ± 27.6 | 48.7% ± 31.4 |
| Rule Precision | 91.5% ± 2.5 | 94.1% ± 10.2 | 89.7% ± 10.4 | 93.2% ± 4.2 |
| Rule F1 | 61.6% ± 17.1 | 59.4% ± 11.8 | 63.9% ± 14.7 | 59.2% ± 27.5 |
| Đúng toán tử | 98.2% ± 3.1 | 100.0% ± 0.0 | 100.0% ± 0.0 | 96.3% ± 6.4 |
| Đúng toán tử và giá trị | 97.7% ± 2.8 | 100.0% ± 0.0 | 98.0% ± 3.4 | 96.3% ± 6.4 |
| Logic Accuracy (nhóm OR) | 38.1% ± 16.5 | không đo được | 33.3% ± 57.7 | 38.9% ± 9.6 |
| Eligibility Accuracy (đúng bậc học) | 83.8% ± 6.4 | 88.4% ± 5.5 | 75.5% ± 21.2 | 84.5% ± 8.2 |
| Eligibility Accuracy (mọi cặp) | 68.3% ± 16.3 | 67.6% ± 10.5 | 71.4% ± 24.8 | 67.6% ± 28.3 |
| Eligibility Macro-F1 (đúng bậc học) | 70.5% ± 13.2 | 80.2% ± 14.8 | 57.0% ± 37.3 | 65.3% ± 21.8 |
| Giữ đúng needs_review | 98.8% ± 2.1 | 98.1% ± 3.3 | 100.0% ± 0.0 | 98.9% ± 1.9 |
| needs_review không cần thiết | 48.1% ± 28.5 | 42.4% ± 13.9 | 56.4% ± 48.9 | 44.4% ± 41.9 |
| Kết luận đủ nhưng sai (cặp) | 1.3 ± 1.5 | 0.7 ± 1.2 | 0.0 ± 0.0 | 0.7 ± 0.6 |
| Kết luận trượt nhưng sai (cặp) | 0.7 ± 1.2 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.7 ± 1.2 |
| Tài liệu trích xuất lỗi | 4.0 ± 2.0 | 1.7 ± 0.6 | 0.7 ± 0.6 | 1.7 ± 1.5 |
| Giây mỗi tài liệu | 2.3 ± 1.1 | 1.9 ± 0.6 | 3.0 ± 2.0 | 2.4 ± 1.1 |
| Số lần gọi LLM mỗi lượt | 10.0 ± 0.0 | 4.0 ± 0.0 | 2.0 ± 0.0 | 4.0 ± 0.0 |
| Token mỗi lượt | không đo được | không đo được | 8860.0 | 18756.0 |

## Loại lỗi, cộng qua mọi lượt

| Loại lỗi | Số lỗi | Python tự phát hiện được |
|---|---|---|
| missing_rule | 27 | Không, cần kiểm tra ngữ nghĩa |
| document_failed | 12 | Có |
| extra_rule | 9 | Không, cần kiểm tra ngữ nghĩa |
| wrong_logic | 5 | Không, cần kiểm tra ngữ nghĩa |
| wrong_operator | 2 | Không, cần kiểm tra ngữ nghĩa |
| wrong_value | 1 | Không, cần kiểm tra ngữ nghĩa |
| wrong_condition_type | 1 | Không, cần kiểm tra ngữ nghĩa |

Tổng: 12 lỗi Python phát hiện được, 45 lỗi ngữ nghĩa.

## Chi tiết lỗi

| Lượt | Tài liệu | Loại | Luật đáp án | Luật trích | Chi tiết |
|---|---|---|---|---|---|
| 1 | scholarship_1_nus.txt | missing_rule | citizenship |  | citizenship |
| 1 | scholarship_1_nus.txt | missing_rule | nus_application |  | program_application_submitted |
| 1 | scholarship_2_kth.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 1 | scholarship_3_sisgp.txt | missing_rule | residence_exclusion |  | lived_in_host_country |
| 1 | scholarship_3_sisgp.txt | missing_rule | study_exclusion |  | studied_in_host_country |
| 1 | scholarship_3_sisgp.txt | missing_rule | prior_si_exclusion |  | previous_award_of_provider |
| 1 | scholarship_3_sisgp.txt | extra_rule |  | r10 | other |
| 1 | scholarship_5_oxford.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 1 | scholarship_6_turkiye.txt | missing_rule | already_graduated |  | previous_level_graduated |
| 1 | scholarship_6_turkiye.txt | missing_rule | general_field |  | program_field |
| 1 | scholarship_6_turkiye.txt | wrong_logic |  |  | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| 1 | scholarship_6_turkiye.txt | wrong_logic |  |  | Nhóm OR thiếu hoặc khác cấu trúc: general_field, general_gpa, health_field, health_gpa |
| 1 | scholarship_6_turkiye.txt | wrong_logic |  |  | Nhóm OR không có trong đáp án: general_gpa, health_field, health_gpa |
| 1 | scholarship_7_twente.txt | missing_rule | country_list |  | citizenship |
| 1 | scholarship_8_commonwealth.txt | missing_rule | course_application |  | program_application_submitted |
| 1 | scholarship_8_commonwealth.txt | missing_rule | uk_government_exclusion |  | host_government_relation |
| 1 | scholarship_8_commonwealth.txt | extra_rule |  | r12 | program_in_eligible_list |
| 1 | scholarship_9_fulbright_vn.txt | wrong_value | field_exclusion | r7 | đáp án program_field not_in dentistry, medicine, nursing, pharmacy; trích program_field not_in medicine |
| 1 | scholarship_9_fulbright_vn.txt | extra_rule |  | r10 | program_field |
| 1 | scholarship_9_fulbright_vn.txt | extra_rule |  | r8 | program_field |
| 1 | scholarship_9_fulbright_vn.txt | extra_rule |  | r9 | program_field |
| 1 | scholarship_x10_eiffel.txt | missing_rule | short_award |  | award_duration_months |
| 1 | scholarship_x10_eiffel.txt | missing_rule | long_award |  | award_duration_months |
| 1 | scholarship_x10_eiffel.txt | missing_rule | not_enrolled_in_france |  | enrolled_in_host_country |
| 1 | scholarship_x10_eiffel.txt | wrong_logic |  |  | Nhóm OR thiếu hoặc khác cấu trúc: long_award, not_enrolled_in_france, short_award |
| 2 | scholarship_1_nus.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 2 | scholarship_2_kth.txt | missing_rule | eligible_program |  | program_in_eligible_list |
| 2 | scholarship_3_sisgp.txt | missing_rule | residence_exclusion |  | lived_in_host_country |
| 2 | scholarship_3_sisgp.txt | missing_rule | study_exclusion |  | studied_in_host_country |
| 2 | scholarship_3_sisgp.txt | missing_rule | prior_si_exclusion |  | previous_award_of_provider |
| 2 | scholarship_5_oxford.txt | missing_rule | citizenship |  | citizenship |
| 2 | scholarship_5_oxford.txt | missing_rule | medicine_exclusion |  | program_field |
| 2 | scholarship_5_oxford.txt | extra_rule |  | r2 | excluded_faculty_program |
| 2 | scholarship_5_oxford.txt | extra_rule |  | r3 | other |
| 2 | scholarship_5_oxford.txt | wrong_condition_type |  | r5 | academic_merit thuộc loại selection, không phải bắt buộc |
| 2 | scholarship_6_turkiye.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 2 | scholarship_7_twente.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 2 | scholarship_8_commonwealth.txt | wrong_operator | citizenship | r3 | đáp án citizenship in bangladesh, belize, botswana, dominica, eswatini, fiji, gabon, gambia, ghana, grenada, guyana, jamaica, kenya, kiribati,; trích citizenship manual |
| 2 | scholarship_8_commonwealth.txt | wrong_operator | permanent_residence | r5 | đáp án permanent_residence_country in bangladesh, belize, botswana, dominica, eswatini, fiji, gabon, gambia, ghana, grenada, guyana, jamaica, kenya, kiribati,; trích permanent_residence_country manual |
| 2 | scholarship_9_fulbright_vn.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 2 | scholarship_x10_eiffel.txt | missing_rule | short_award |  | award_duration_months |
| 2 | scholarship_x10_eiffel.txt | missing_rule | long_award |  | award_duration_months |
| 2 | scholarship_x10_eiffel.txt | missing_rule | not_enrolled_in_france |  | enrolled_in_host_country |
| 2 | scholarship_x10_eiffel.txt | wrong_logic |  |  | Nhóm OR thiếu hoặc khác cấu trúc: long_award, not_enrolled_in_france, short_award |
| 3 | scholarship_1_nus.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 3 | scholarship_2_kth.txt | missing_rule | eligible_program |  | program_in_eligible_list |
| 3 | scholarship_3_sisgp.txt | missing_rule | residence_exclusion |  | lived_in_host_country |
| 3 | scholarship_3_sisgp.txt | missing_rule | study_exclusion |  | studied_in_host_country |
| 3 | scholarship_3_sisgp.txt | missing_rule | prior_si_exclusion |  | previous_award_of_provider |
| 3 | scholarship_3_sisgp.txt | extra_rule |  | rule_10 | other |
| 3 | scholarship_5_oxford.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / RateLimitError / HTTP 429 / Check provider quota/rate limits before running again. |
| 3 | scholarship_6_turkiye.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / RateLimitError / HTTP 429 / Check provider quota/rate limits before running again. |
| 3 | scholarship_7_twente.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / RateLimitError / HTTP 429 / Check provider quota/rate limits before running again. |
| 3 | scholarship_8_commonwealth.txt | missing_rule | course_application |  | program_application_submitted |
| 3 | scholarship_8_commonwealth.txt | extra_rule |  | r12 | program_in_eligible_list |
| 3 | scholarship_9_fulbright_vn.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / RateLimitError / HTTP 429 / Check provider quota/rate limits before running again. |
| 3 | scholarship_x10_eiffel.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / RateLimitError / HTTP 429 / Check provider quota/rate limits before running again. |
