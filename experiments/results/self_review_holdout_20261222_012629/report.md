# Kết quả: self_review

Bộ dữ liệu: holdout. Model: gemini/gemini-3.5-flash-lite. Số lượt: 3.

Quyết định được tính theo tài liệu đã cung cấp, không xét hạn nộp. Đáp án là bộ luật viết tay, cần được rà soát độc lập trước khi dùng trong báo cáo.

| Tiêu chí | Tổng | simple | medium | complex |
|---|---|---|---|---|
| Evidence Grounding | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Rule Completeness (đúng hoàn toàn) | 83.8% ± 3.3 | 92.9% ± 0.0 | 81.5% ± 11.1 | 82.0% ± 2.6 |
| Rule Detection (có nhận ra điều kiện) | 85.0% ± 1.2 | 92.9% ± 0.0 | 85.2% ± 6.4 | 82.0% ± 2.6 |
| Rule Precision | 89.7% ± 0.9 | 92.9% ± 0.0 | 81.5% ± 2.8 | 95.1% ± 1.6 |
| Rule F1 | 86.6% ± 2.1 | 92.9% ± 0.0 | 81.2% ± 6.0 | 88.1% ± 1.0 |
| Đúng toán tử | 98.0% ± 3.5 | 100.0% ± 0.0 | 92.9% ± 12.4 | 100.0% ± 0.0 |
| Đúng toán tử và giá trị | 98.0% ± 3.5 | 100.0% ± 0.0 | 92.9% ± 12.4 | 100.0% ± 0.0 |
| Logic Accuracy (nhóm OR) | 60.0% ± 6.7 | 100.0% ± 0.0 | 66.7% ± 16.5 | 47.6% ± 21.8 |
| Eligibility Accuracy (đúng bậc học) | 93.4% ± 1.2 | 100.0% ± 0.0 | 94.7% ± 3.5 | 90.9% ± 2.3 |
| Eligibility Accuracy (mọi cặp) | 95.8% ± 0.8 | 100.0% ± 0.0 | 96.1% ± 2.5 | 93.3% ± 1.7 |
| Eligibility Macro-F1 (đúng bậc học) | 90.1% ± 1.7 | 100.0% ± 0.0 | 90.0% ± 5.1 | 85.6% ± 3.7 |
| Giữ đúng needs_review | 94.4% ± 2.0 | 100.0% ± 0.0 | 95.6% ± 5.5 | 92.6% ± 1.6 |
| needs_review không cần thiết | 10.5% ± 5.3 | 0.0% ± 0.0 | 11.1% ± 9.6 | 16.7% ± 7.2 |
| Kết luận đủ nhưng sai (cặp) | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Kết luận trượt nhưng sai (cặp) | 4.3 ± 1.5 | 0.0 ± 0.0 | 1.7 ± 2.1 | 2.7 ± 0.6 |
| Tài liệu LLM trả kết quả hỏng | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Giây mỗi tài liệu, không tính chờ | 26.3 ± 3.9 | 14.6 ± 1.3 | 25.4 ± 9.4 | 33.0 ± 1.7 |
| Số lần gọi LLM có trả lời mỗi lượt | 32.7 ± 2.1 | 5.0 ± 0.0 | 13.0 ± 1.7 | 14.7 ± 0.6 |
| Token mỗi lượt | 250213.0 ± 19171.5 | 33153.0 ± 411.1 | 94575.3 ± 17106.6 | 122484.7 ± 3107.6 |
| Số lần gọi lại do 429/503 | 15.0 ± 2.6 | 0.7 ± 1.2 | 4.7 ± 2.9 | 9.7 ± 3.8 |

## Theo từng học bổng, cộng qua mọi lượt

| Học bổng | Mức | Số lần trích | Completeness | Precision | Nhóm OR đúng |
|---|---|---|---|---|---|
| h1_chevening.txt | medium | 3 | 71.8% | 75.7% | 2/6 |
| h2_australia_awards_vn.txt | complex | 3 | 75.0% | 90.0% | 4/9 |
| h3_gks_graduate.txt | complex | 3 | 89.5% | 100.0% | 6/12 |
| h4_mext_research.txt | medium | 3 | 90.5% | 86.4% | 12/15 |
| h5_nzua_vietnam.txt | simple | 3 | 92.9% | 92.9% | 3/3 |

## Loại lỗi, cộng qua mọi lượt

| Loại lỗi | Số lỗi | Python phát hiện được | Cần kiểm tra ngữ nghĩa |
|---|---|---|---|
| missing_rule | 34 | 3 | 31 |
| wrong_logic | 23 | 0 | 23 |
| extra_rule | 20 | 0 | 20 |
| wrong_operator | 3 | 0 | 3 |
| wrong_condition_type | 2 | 0 | 2 |

Tổng: 3 lỗi Python phát hiện được, 79 lỗi cần kiểm tra ngữ nghĩa.

Kiểm tra câu chưa được trích dẫn đưa ra 6 cảnh báo, trong đó 3 cảnh báo chỉ đúng chỗ có điều kiện bị sót.

## Chi tiết lỗi

| Lượt | Tài liệu | Loại | Luật đáp án | Luật trích | Python thấy | Chi tiết |
|---|---|---|---|---|---|---|
| 1 | h1_chevening.txt | missing_rule | overseas_territory |  | không | other |
| 1 | h1_chevening.txt | missing_rule | bno_hong_kong |  | không | other |
| 1 | h1_chevening.txt | missing_rule | fellowship_exception |  | không | other |
| 1 | h1_chevening.txt | extra_rule |  | r10 | không | other |
| 1 | h1_chevening.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: bno_hong_kong, not_british, overseas_territory |
| 1 | h1_chevening.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: fellowship_exception, no_previous_award |
| 1 | h2_australia_awards_vn.txt | missing_rule | not_permanent_resident |  | không | other |
| 1 | h2_australia_awards_vn.txt | missing_rule | not_military |  | không | other |
| 1 | h2_australia_awards_vn.txt | missing_rule | work_24_months |  | không | other |
| 1 | h2_australia_awards_vn.txt | wrong_condition_type | return_home | r9 | không | Điều kiện bắt buộc bị ghi là obligation |
| 1 | h2_australia_awards_vn.txt | missing_rule | previous_award_exception |  | không | other |
| 1 | h2_australia_awards_vn.txt | extra_rule |  | r6 | không | military_service_completed |
| 1 | h2_australia_awards_vn.txt | extra_rule |  | r8 | không | work_experience |
| 1 | h2_australia_awards_vn.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: no_previous_award, previous_award_exception |
| 1 | h3_gks_graduate.txt | missing_rule | exchange_exception |  | có | other |
| 1 | h3_gks_graduate.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: exchange_exception, no_previous_gks |
| 1 | h4_mext_research.txt | missing_rule | renounce_exception |  | không | other |
| 1 | h4_mext_research.txt | missing_rule | not_military |  | không | other |
| 1 | h4_mext_research.txt | extra_rule |  | rule_dual_citizenship_renounce | không | lost_host_country_citizenship |
| 1 | h4_mext_research.txt | extra_rule |  | rule_dual_citizenship_residence | không | resident_in_home_country |
| 1 | h4_mext_research.txt | extra_rule |  | rule_home_government_employee | không | home_government_employee |
| 1 | h4_mext_research.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: not_japanese, renounce_exception |
| 1 | h5_nzua_vietnam.txt | missing_rule | not_permanent_resident |  | không | other |
| 1 | h5_nzua_vietnam.txt | extra_rule |  | r8 | không | permanent_residence_country |
| 2 | h1_chevening.txt | missing_rule | no_government_relation |  | không | host_government_relation |
| 2 | h1_chevening.txt | extra_rule |  | r10 | không | other |
| 2 | h1_chevening.txt | extra_rule |  | r14 | không | other |
| 2 | h1_chevening.txt | extra_rule |  | r9a | không | other |
| 2 | h1_chevening.txt | extra_rule |  | r9b | không | other |
| 2 | h2_australia_awards_vn.txt | missing_rule | not_permanent_resident |  | không | other |
| 2 | h2_australia_awards_vn.txt | missing_rule | work_24_months |  | không | other |
| 2 | h2_australia_awards_vn.txt | wrong_condition_type | return_home | r9 | không | Điều kiện bắt buộc bị ghi là obligation |
| 2 | h2_australia_awards_vn.txt | missing_rule | previous_award_exception |  | không | other |
| 2 | h2_australia_awards_vn.txt | missing_rule | public_sector |  | không | home_government_employee |
| 2 | h2_australia_awards_vn.txt | missing_rule | private_or_ngo |  | không | other |
| 2 | h2_australia_awards_vn.txt | extra_rule |  | r8 | không | work_experience |
| 2 | h2_australia_awards_vn.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: ielts, ielts_section, toefl, toefl_section |
| 2 | h2_australia_awards_vn.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: no_previous_award, previous_award_exception |
| 2 | h2_australia_awards_vn.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: gpa_private, gpa_public, ielts, ielts_section, private_or_ngo, public_sector, toefl, toefl_section |
| 2 | h2_australia_awards_vn.txt | wrong_logic |  |  | không | Nhóm OR không có trong đáp án: gpa_private, gpa_public, ielts, ielts_section, toefl, toefl_section |
| 2 | h2_australia_awards_vn.txt | wrong_logic |  |  | không | Nhóm OR không có trong đáp án: ielts, toefl |
| 2 | h3_gks_graduate.txt | missing_rule | expected_graduate |  | không | graduates_within_allowed_time |
| 2 | h3_gks_graduate.txt | missing_rule | exchange_exception |  | có | other |
| 2 | h3_gks_graduate.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: bachelor, expected_graduate |
| 2 | h3_gks_graduate.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: exchange_exception, no_previous_gks |
| 2 | h4_mext_research.txt | missing_rule | not_military |  | không | other |
| 2 | h4_mext_research.txt | extra_rule |  | rule_dual_citizenship_outside | không | lived_in_host_country |
| 2 | h4_mext_research.txt | extra_rule |  | rule_home_government_employee | không | home_government_employee |
| 2 | h4_mext_research.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: not_japanese, renounce_exception |
| 2 | h4_mext_research.txt | wrong_logic |  |  | không | Nhóm OR không có trong đáp án: extra:rule_dual_citizenship_outside, not_japanese, renounce_exception |
| 2 | h5_nzua_vietnam.txt | missing_rule | not_permanent_resident |  | không | other |
| 2 | h5_nzua_vietnam.txt | extra_rule |  | r9 | không | permanent_residence_country |
| 3 | h1_chevening.txt | missing_rule | three_courses |  | không | program_application_submitted |
| 3 | h1_chevening.txt | wrong_operator | not_british | r6 | không | đáp án has_host_country_nationality is False; trích has_host_country_nationality manual |
| 3 | h1_chevening.txt | missing_rule | overseas_territory |  | không | other |
| 3 | h1_chevening.txt | missing_rule | bno_hong_kong |  | không | other |
| 3 | h1_chevening.txt | wrong_operator | no_government_relation | r7 | không | đáp án host_government_relation is False; trích host_government_relation manual |
| 3 | h1_chevening.txt | wrong_operator | no_previous_award | r8 | không | đáp án previous_award_of_provider is False; trích previous_award_of_provider manual |
| 3 | h1_chevening.txt | missing_rule | fellowship_exception |  | không | other |
| 3 | h1_chevening.txt | extra_rule |  | r10 | không | other |
| 3 | h1_chevening.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: bno_hong_kong, not_british, overseas_territory |
| 3 | h1_chevening.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: fellowship_exception, no_previous_award |
| 3 | h2_australia_awards_vn.txt | missing_rule | not_permanent_resident |  | không | other |
| 3 | h2_australia_awards_vn.txt | missing_rule | partner |  | không | other |
| 3 | h2_australia_awards_vn.txt | missing_rule | work_24_months |  | không | other |
| 3 | h2_australia_awards_vn.txt | missing_rule | previous_award_exception |  | không | other |
| 3 | h2_australia_awards_vn.txt | extra_rule |  | r5 | không | marital_status |
| 3 | h2_australia_awards_vn.txt | extra_rule |  | r8 | không | work_experience |
| 3 | h2_australia_awards_vn.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: no_previous_award, previous_award_exception |
| 3 | h3_gks_graduate.txt | missing_rule | under_45 |  | không | age |
| 3 | h3_gks_graduate.txt | missing_rule | expected_graduate |  | không | graduates_within_allowed_time |
| 3 | h3_gks_graduate.txt | missing_rule | exchange_exception |  | có | other |
| 3 | h3_gks_graduate.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: professor_oda, under_40, under_45 |
| 3 | h3_gks_graduate.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: bachelor, expected_graduate |
| 3 | h3_gks_graduate.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: exchange_exception, no_previous_gks |
| 3 | h3_gks_graduate.txt | wrong_logic |  |  | không | Nhóm OR không có trong đáp án: professor_oda, under_40 |
| 3 | h4_mext_research.txt | missing_rule | bachelor |  | không | bachelor_completed |
| 3 | h4_mext_research.txt | extra_rule |  | rule_education_2 | không | other |
| 3 | h4_mext_research.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: bachelor, sixteen_years |
| 3 | h4_mext_research.txt | wrong_logic |  |  | không | Nhóm OR không có trong đáp án: extra:rule_education_2, sixteen_years |
| 3 | h5_nzua_vietnam.txt | missing_rule | not_permanent_resident |  | không | other |
| 3 | h5_nzua_vietnam.txt | extra_rule |  | r8 | không | permanent_residence_country |
