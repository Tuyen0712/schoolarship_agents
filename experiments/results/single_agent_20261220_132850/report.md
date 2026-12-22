# Kết quả: single_agent

Model: gemini/gemini-3.5-flash-lite. Số lượt: 3.

Quyết định được tính theo tài liệu đã cung cấp, không xét hạn nộp. Đáp án là bộ luật viết tay, cần được rà soát độc lập trước khi dùng trong báo cáo.

| Tiêu chí | Tổng | simple | medium | complex |
|---|---|---|---|---|
| Evidence Grounding | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Rule Completeness (đúng hoàn toàn) | 59.7% ± 16.9 | 62.1% ± 22.4 | 68.1% ± 21.4 | 54.7% ± 22.5 |
| Rule Detection (có nhận ra điều kiện) | 60.4% ± 17.4 | 62.1% ± 22.4 | 71.0% ± 20.5 | 54.7% ± 22.5 |
| Rule Precision | 92.1% ± 5.1 | 93.0% ± 7.6 | 82.9% ± 11.7 | 97.0% ± 5.2 |
| Rule F1 | 71.2% ± 11.8 | 72.1% ± 16.3 | 74.1% ± 17.4 | 67.8% ± 19.8 |
| Đúng toán tử | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Đúng toán tử và giá trị | 98.9% ± 1.0 | 100.0% ± 0.0 | 95.0% ± 4.6 | 100.0% ± 0.0 |
| Logic Accuracy (nhóm OR) | 38.1% ± 16.5 | không đo được | 100.0% ± 0.0 | 27.8% ± 19.2 |
| Eligibility Accuracy (đúng bậc học) | 87.7% ± 6.1 | 89.9% ± 6.3 | 94.4% ± 5.1 | 80.6% ± 7.5 |
| Eligibility Accuracy (mọi cặp) | 76.8% ± 14.8 | 82.1% ± 17.2 | 89.3% ± 14.2 | 65.2% ± 22.9 |
| Eligibility Macro-F1 (đúng bậc học) | 75.4% ± 14.8 | 77.5% ± 12.1 | 85.7% ± 20.4 | 60.8% ± 18.1 |
| Giữ đúng needs_review | 96.8% ± 1.8 | 96.2% ± 3.3 | 100.0% ± 0.0 | 95.7% ± 1.9 |
| needs_review không cần thiết | 31.5% ± 18.9 | 30.3% ± 22.9 | 12.8% ± 11.8 | 52.8% ± 26.8 |
| Kết luận đủ nhưng sai (cặp) | 2.7 ± 1.5 | 1.3 ± 1.2 | 0.0 ± 0.0 | 1.3 ± 0.6 |
| Kết luận trượt nhưng sai (cặp) | 0.7 ± 0.6 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.7 ± 0.6 |
| Tài liệu trích xuất lỗi | 3.0 ± 2.0 | 1.0 ± 1.0 | 0.3 ± 0.6 | 1.7 ± 1.2 |
| Giây mỗi tài liệu | 3.4 ± 0.5 | 3.3 ± 1.0 | 3.9 ± 1.1 | 3.3 ± 0.7 |
| Số lần gọi LLM mỗi lượt | 10.0 ± 0.0 | 4.0 ± 0.0 | 2.0 ± 0.0 | 4.0 ± 0.0 |
| Token mỗi lượt | không đo được | 14873.0 | 8377.5 ± 384.0 | không đo được |

## Loại lỗi, cộng qua mọi lượt

| Loại lỗi | Số lỗi | Python tự phát hiện được |
|---|---|---|
| missing_rule | 30 | Không, cần kiểm tra ngữ nghĩa |
| extra_rule | 13 | Không, cần kiểm tra ngữ nghĩa |
| document_failed | 9 | Có |
| wrong_logic | 7 | Không, cần kiểm tra ngữ nghĩa |
| wrong_condition_type | 2 | Không, cần kiểm tra ngữ nghĩa |
| wrong_value | 2 | Không, cần kiểm tra ngữ nghĩa |

Tổng: 9 lỗi Python phát hiện được, 54 lỗi ngữ nghĩa.

## Chi tiết lỗi

| Lượt | Tài liệu | Loại | Luật đáp án | Luật trích | Chi tiết |
|---|---|---|---|---|---|
| 1 | scholarship_1_nus.txt | missing_rule | citizenship |  | citizenship |
| 1 | scholarship_1_nus.txt | missing_rule | nus_application |  | program_application_submitted |
| 1 | scholarship_2_kth.txt | missing_rule | eligible_program |  | program_in_eligible_list |
| 1 | scholarship_3_sisgp.txt | missing_rule | residence_exclusion |  | lived_in_host_country |
| 1 | scholarship_3_sisgp.txt | missing_rule | study_exclusion |  | studied_in_host_country |
| 1 | scholarship_3_sisgp.txt | missing_rule | prior_si_exclusion |  | previous_award_of_provider |
| 1 | scholarship_5_oxford.txt | missing_rule | citizenship |  | citizenship |
| 1 | scholarship_5_oxford.txt | missing_rule | medicine_exclusion |  | program_field |
| 1 | scholarship_5_oxford.txt | extra_rule |  | r2 | excluded_faculty_program |
| 1 | scholarship_5_oxford.txt | extra_rule |  | r3 | other |
| 1 | scholarship_5_oxford.txt | wrong_condition_type |  | r5 | academic_merit thuộc loại selection, không phải bắt buộc |
| 1 | scholarship_6_turkiye.txt | missing_rule | graduating_before_august |  | graduates_within_allowed_time |
| 1 | scholarship_6_turkiye.txt | missing_rule | general_field |  | program_field |
| 1 | scholarship_6_turkiye.txt | missing_rule | health_field |  | program_field |
| 1 | scholarship_6_turkiye.txt | wrong_logic |  |  | Nhóm OR thiếu hoặc khác cấu trúc: general_field, general_gpa, health_field, health_gpa |
| 1 | scholarship_6_turkiye.txt | wrong_logic |  |  | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| 1 | scholarship_6_turkiye.txt | wrong_logic |  |  | Nhóm OR không có trong đáp án: general_gpa, health_gpa |
| 1 | scholarship_7_twente.txt | missing_rule | country_list |  | citizenship |
| 1 | scholarship_9_fulbright_vn.txt | wrong_value | field_exclusion | r7 | đáp án program_field not_in dentistry, medicine, nursing, pharmacy; trích program_field not_in medicine |
| 1 | scholarship_9_fulbright_vn.txt | extra_rule |  | r10 | program_field |
| 1 | scholarship_9_fulbright_vn.txt | extra_rule |  | r8 | program_field |
| 1 | scholarship_9_fulbright_vn.txt | extra_rule |  | r9 | program_field |
| 1 | scholarship_x10_eiffel.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 2 | scholarship_1_nus.txt | missing_rule | citizenship |  | citizenship |
| 2 | scholarship_1_nus.txt | extra_rule |  | r3 | has_host_country_nationality |
| 2 | scholarship_3_sisgp.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 2 | scholarship_4_chalmers.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 2 | scholarship_5_oxford.txt | missing_rule | citizenship |  | citizenship |
| 2 | scholarship_6_turkiye.txt | missing_rule | graduating_before_august |  | graduates_within_allowed_time |
| 2 | scholarship_6_turkiye.txt | missing_rule | general_field |  | program_field |
| 2 | scholarship_6_turkiye.txt | missing_rule | health_field |  | program_field |
| 2 | scholarship_6_turkiye.txt | extra_rule |  | r7 | scholarship_field_area |
| 2 | scholarship_6_turkiye.txt | extra_rule |  | r9 | scholarship_field_area |
| 2 | scholarship_6_turkiye.txt | wrong_logic |  |  | Nhóm OR thiếu hoặc khác cấu trúc: general_field, general_gpa, health_field, health_gpa |
| 2 | scholarship_6_turkiye.txt | wrong_logic |  |  | Nhóm OR thiếu hoặc khác cấu trúc: already_graduated, graduating_before_august |
| 2 | scholarship_6_turkiye.txt | wrong_logic |  |  | Nhóm OR không có trong đáp án: extra:r7, extra:r9, general_gpa, health_gpa |
| 2 | scholarship_7_twente.txt | missing_rule | country_list |  | citizenship |
| 2 | scholarship_7_twente.txt | extra_rule |  | rule_class_rank_min | class_rank_top_percent |
| 2 | scholarship_8_commonwealth.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 2 | scholarship_9_fulbright_vn.txt | wrong_value | field_exclusion | r7 | đáp án program_field not_in dentistry, medicine, nursing, pharmacy; trích program_field not_in medicine |
| 2 | scholarship_9_fulbright_vn.txt | extra_rule |  | r10 | program_field |
| 2 | scholarship_9_fulbright_vn.txt | extra_rule |  | r8 | program_field |
| 2 | scholarship_9_fulbright_vn.txt | extra_rule |  | r9 | program_field |
| 2 | scholarship_x10_eiffel.txt | missing_rule | short_award |  | award_duration_months |
| 2 | scholarship_x10_eiffel.txt | missing_rule | long_award |  | award_duration_months |
| 2 | scholarship_x10_eiffel.txt | missing_rule | not_enrolled_in_france |  | enrolled_in_host_country |
| 2 | scholarship_x10_eiffel.txt | wrong_logic |  |  | Nhóm OR thiếu hoặc khác cấu trúc: long_award, not_enrolled_in_france, short_award |
| 3 | scholarship_1_nus.txt | missing_rule | citizenship |  | citizenship |
| 3 | scholarship_1_nus.txt | missing_rule | nus_application |  | program_application_submitted |
| 3 | scholarship_2_kth.txt | missing_rule | eligible_program |  | program_in_eligible_list |
| 3 | scholarship_3_sisgp.txt | missing_rule | duration |  | duration_years |
| 3 | scholarship_3_sisgp.txt | missing_rule | residence_exclusion |  | lived_in_host_country |
| 3 | scholarship_3_sisgp.txt | missing_rule | study_exclusion |  | studied_in_host_country |
| 3 | scholarship_3_sisgp.txt | missing_rule | prior_si_exclusion |  | previous_award_of_provider |
| 3 | scholarship_4_chalmers.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 3 | scholarship_5_oxford.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 3 | scholarship_6_turkiye.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 3 | scholarship_7_twente.txt | missing_rule | country_list |  | citizenship |
| 3 | scholarship_7_twente.txt | wrong_condition_type | class_rank | r11 | Điều kiện bắt buộc bị ghi là selection |
| 3 | scholarship_8_commonwealth.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
| 3 | scholarship_9_fulbright_vn.txt | missing_rule | field_exclusion |  | program_field |
| 3 | scholarship_9_fulbright_vn.txt | extra_rule |  | r7 | excluded_faculty_program |
| 3 | scholarship_x10_eiffel.txt | document_failed |  |  | provider=gemini / model=gemini-3.5-flash-lite / InternalServerError / HTTP 503 / Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable. |
