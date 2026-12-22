# Kết quả: single_agent

Bộ dữ liệu: holdout2. Model: gemini/gemini-3.5-flash-lite. Số lượt: 3.

Quyết định được tính theo tài liệu đã cung cấp, không xét hạn nộp. Đáp án là bộ luật viết tay, cần được rà soát độc lập trước khi dùng trong báo cáo.

| Tiêu chí | Tổng | medium | complex |
|---|---|---|---|
| Evidence Grounding | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Rule Completeness (đúng hoàn toàn) | 47.4% ± 11.5 | 70.8% ± 9.6 | 30.3% ± 13.1 |
| Rule Detection (có nhận ra điều kiện) | 47.4% ± 11.5 | 70.8% ± 9.6 | 30.3% ± 13.1 |
| Rule Precision | 84.0% ± 14.2 | 84.9% ± 13.7 | 82.8% ± 15.2 |
| Rule F1 | 59.5% ± 8.1 | 76.4% ± 5.2 | 42.9% ± 12.4 |
| Đúng toán tử | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Đúng toán tử và giá trị | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Logic Accuracy (nhóm OR) | 8.3% ± 14.4 | 0.0% ± 0.0 | 9.5% ± 16.5 |
| Eligibility Accuracy (đúng bậc học) | 38.2% ± 17.5 | 85.1% ± 2.0 | 17.9% ± 24.6 |
| Eligibility Accuracy (mọi cặp) | 47.9% ± 14.7 | 88.6% ± 1.5 | 27.6% ± 21.7 |
| Eligibility Macro-F1 (đúng bậc học) | 29.8% ± 8.4 | 81.0% ± 3.0 | 15.4% ± 12.0 |
| Giữ đúng needs_review | 32.9% ± 17.3 | 82.6% ± 0.0 | 14.5% ± 23.8 |
| needs_review không cần thiết | 3.0% ± 5.2 | 5.6% ± 9.6 | 0.0% ± 0.0 |
| Kết luận đủ nhưng sai (cặp) | 30.7 ± 30.5 | 0.0 ± 0.0 | 30.7 ± 30.5 |
| Kết luận trượt nhưng sai (cặp) | 28.3 ± 19.3 | 4.0 ± 0.0 | 24.3 ± 19.3 |
| Tài liệu LLM trả kết quả hỏng | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Giây mỗi tài liệu, không tính chờ | 8.0 ± 2.5 | 14.5 ± 4.9 | 4.8 ± 2.8 |
| Số lần gọi LLM có trả lời mỗi lượt | 3.0 ± 0.0 | 1.0 ± 0.0 | 2.0 ± 0.0 |
| Token mỗi lượt | 12294.3 ± 828.6 | 4870.3 ± 381.0 | 7424.0 ± 508.6 |
| Số lần gọi lại do 429/503 | 0.7 ± 1.2 | 0.0 ± 0.0 | 0.7 ± 1.2 |

## Theo từng học bổng, cộng qua mọi lượt

| Học bổng | Mức | Số lần trích | Completeness | Precision | Nhóm OR đúng |
|---|---|---|---|---|---|
| h6_stipendium_hungaricum.txt | complex | 3 | 25.0% | 69.2% | 0/12 |
| h7_adb_japan_scholarship.txt | medium | 3 | 70.8% | 82.9% | 0/3 |
| h8_erasmus_mundus_eimas.txt | complex | 3 | 36.7% | 91.7% | 2/9 |

## Loại lỗi, cộng qua mọi lượt

| Loại lỗi | Số lỗi | Python phát hiện được | Cần kiểm tra ngữ nghĩa |
|---|---|---|---|
| missing_rule | 60 | 48 | 12 |
| wrong_logic | 22 | 0 | 22 |
| extra_rule | 12 | 0 | 12 |

Tổng: 48 lỗi Python phát hiện được, 46 lỗi cần kiểm tra ngữ nghĩa.

Kiểm tra câu chưa được trích dẫn đưa ra 55 cảnh báo, trong đó 38 cảnh báo chỉ đúng chỗ có điều kiện bị sót.

## Chi tiết lỗi

| Lượt | Tài liệu | Loại | Luật đáp án | Luật trích | Python thấy | Chi tiết |
|---|---|---|---|---|---|---|
| 1 | h6_stipendium_hungaricum.txt | missing_rule | citizenship |  | có | citizenship |
| 1 | h6_stipendium_hungaricum.txt | missing_rule | dance_exception |  | có | other |
| 1 | h6_stipendium_hungaricum.txt | missing_rule | previous_level |  | có | previous_level_graduated |
| 1 | h6_stipendium_hungaricum.txt | missing_rule | final_year |  | có | graduates_within_allowed_time |
| 1 | h6_stipendium_hungaricum.txt | missing_rule | no_previous_award |  | có | previous_award_of_provider |
| 1 | h6_stipendium_hungaricum.txt | missing_rule | higher_level_exception |  | có | other |
| 1 | h6_stipendium_hungaricum.txt | missing_rule | not_studying_in_hungary |  | có | enrolled_in_host_country |
| 1 | h6_stipendium_hungaricum.txt | missing_rule | same_school_exception |  | có | other |
| 1 | h6_stipendium_hungaricum.txt | missing_rule | language |  | không | other |
| 1 | h6_stipendium_hungaricum.txt | extra_rule |  | r3 | không | dual_citizenship |
| 1 | h6_stipendium_hungaricum.txt | extra_rule |  | r5 | không | other_english_certificate_met |
| 1 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: final_year, previous_level |
| 1 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: not_studying_in_hungary, same_school_exception |
| 1 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: age_18, dance_exception |
| 1 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: higher_level_exception, no_previous_award |
| 1 | h7_adb_japan_scholarship.txt | missing_rule | work_2_years |  | không | post_graduation_work_years |
| 1 | h7_adb_japan_scholarship.txt | missing_rule | english |  | không | other |
| 1 | h7_adb_japan_scholarship.txt | missing_rule | age_waiver |  | có | other |
| 1 | h7_adb_japan_scholarship.txt | missing_rule | not_in_graduate_study |  | không | other |
| 1 | h7_adb_japan_scholarship.txt | missing_rule | no_adb_relation |  | không | other |
| 1 | h7_adb_japan_scholarship.txt | extra_rule |  | rule_adb_relation | không | host_government_relation |
| 1 | h7_adb_japan_scholarship.txt | extra_rule |  | rule_not_enrolled | không | previous_level_graduated |
| 1 | h7_adb_japan_scholarship.txt | extra_rule |  | rule_other_english | không | other_english_certificate_met |
| 1 | h7_adb_japan_scholarship.txt | extra_rule |  | rule_work_experience | không | work_experience |
| 1 | h7_adb_japan_scholarship.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: age_35, age_waiver |
| 1 | h8_erasmus_mundus_eimas.txt | missing_rule | final_year |  | không | graduates_within_allowed_time |
| 1 | h8_erasmus_mundus_eimas.txt | missing_rule | field |  | có | other |
| 1 | h8_erasmus_mundus_eimas.txt | missing_rule | other_field_exception |  | có | other |
| 1 | h8_erasmus_mundus_eimas.txt | missing_rule | grade |  | có | gpa |
| 1 | h8_erasmus_mundus_eimas.txt | missing_rule | ielts |  | có | ielts |
| 1 | h8_erasmus_mundus_eimas.txt | missing_rule | toefl |  | có | toefl_ibt |
| 1 | h8_erasmus_mundus_eimas.txt | missing_rule | cambridge |  | có | other_english_certificate_met |
| 1 | h8_erasmus_mundus_eimas.txt | missing_rule | exemption |  | có | english_exemption |
| 1 | h8_erasmus_mundus_eimas.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: field, other_field_exception |
| 1 | h8_erasmus_mundus_eimas.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: cambridge, exemption, ielts, toefl |
| 1 | h8_erasmus_mundus_eimas.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: bachelor, final_year |
| 2 | h6_stipendium_hungaricum.txt | missing_rule | degree |  | có | target_degree |
| 2 | h6_stipendium_hungaricum.txt | missing_rule | dance_exception |  | có | other |
| 2 | h6_stipendium_hungaricum.txt | missing_rule | previous_level |  | có | previous_level_graduated |
| 2 | h6_stipendium_hungaricum.txt | missing_rule | final_year |  | có | graduates_within_allowed_time |
| 2 | h6_stipendium_hungaricum.txt | missing_rule | no_previous_award |  | có | previous_award_of_provider |
| 2 | h6_stipendium_hungaricum.txt | missing_rule | higher_level_exception |  | có | other |
| 2 | h6_stipendium_hungaricum.txt | missing_rule | not_studying_in_hungary |  | có | enrolled_in_host_country |
| 2 | h6_stipendium_hungaricum.txt | missing_rule | same_school_exception |  | có | other |
| 2 | h6_stipendium_hungaricum.txt | missing_rule | language |  | có | other |
| 2 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: final_year, previous_level |
| 2 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: not_studying_in_hungary, same_school_exception |
| 2 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: age_18, dance_exception |
| 2 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: higher_level_exception, no_previous_award |
| 2 | h7_adb_japan_scholarship.txt | missing_rule | citizenship |  | có | citizenship |
| 2 | h7_adb_japan_scholarship.txt | missing_rule | merit |  | không | academic_merit |
| 2 | h7_adb_japan_scholarship.txt | missing_rule | english |  | có | other |
| 2 | h7_adb_japan_scholarship.txt | missing_rule | age_waiver |  | có | other |
| 2 | h7_adb_japan_scholarship.txt | missing_rule | no_adb_relation |  | có | other |
| 2 | h7_adb_japan_scholarship.txt | missing_rule | not_institution_staff |  | có | other |
| 2 | h7_adb_japan_scholarship.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: age_35, age_waiver |
| 2 | h8_erasmus_mundus_eimas.txt | missing_rule | final_year |  | không | graduates_within_allowed_time |
| 2 | h8_erasmus_mundus_eimas.txt | missing_rule | field |  | có | other |
| 2 | h8_erasmus_mundus_eimas.txt | missing_rule | other_field_exception |  | có | other |
| 2 | h8_erasmus_mundus_eimas.txt | missing_rule | grade |  | có | gpa |
| 2 | h8_erasmus_mundus_eimas.txt | missing_rule | ielts |  | có | ielts |
| 2 | h8_erasmus_mundus_eimas.txt | missing_rule | toefl |  | có | toefl_ibt |
| 2 | h8_erasmus_mundus_eimas.txt | missing_rule | cambridge |  | có | other_english_certificate_met |
| 2 | h8_erasmus_mundus_eimas.txt | missing_rule | exemption |  | có | english_exemption |
| 2 | h8_erasmus_mundus_eimas.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: field, other_field_exception |
| 2 | h8_erasmus_mundus_eimas.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: cambridge, exemption, ielts, toefl |
| 2 | h8_erasmus_mundus_eimas.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: bachelor, final_year |
| 3 | h6_stipendium_hungaricum.txt | missing_rule | citizenship |  | có | citizenship |
| 3 | h6_stipendium_hungaricum.txt | missing_rule | dance_exception |  | có | other |
| 3 | h6_stipendium_hungaricum.txt | missing_rule | previous_level |  | có | previous_level_graduated |
| 3 | h6_stipendium_hungaricum.txt | missing_rule | final_year |  | có | graduates_within_allowed_time |
| 3 | h6_stipendium_hungaricum.txt | missing_rule | no_previous_award |  | có | previous_award_of_provider |
| 3 | h6_stipendium_hungaricum.txt | missing_rule | higher_level_exception |  | có | other |
| 3 | h6_stipendium_hungaricum.txt | missing_rule | not_studying_in_hungary |  | có | enrolled_in_host_country |
| 3 | h6_stipendium_hungaricum.txt | missing_rule | same_school_exception |  | có | other |
| 3 | h6_stipendium_hungaricum.txt | missing_rule | language |  | không | other |
| 3 | h6_stipendium_hungaricum.txt | extra_rule |  | r3 | không | dual_citizenship |
| 3 | h6_stipendium_hungaricum.txt | extra_rule |  | r5 | không | other_english_certificate_met |
| 3 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: final_year, previous_level |
| 3 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: not_studying_in_hungary, same_school_exception |
| 3 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: age_18, dance_exception |
| 3 | h6_stipendium_hungaricum.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: higher_level_exception, no_previous_award |
| 3 | h7_adb_japan_scholarship.txt | missing_rule | no_developed_dual |  | không | dual_citizenship |
| 3 | h7_adb_japan_scholarship.txt | missing_rule | age_waiver |  | không | other |
| 3 | h7_adb_japan_scholarship.txt | missing_rule | not_in_graduate_study |  | không | other |
| 3 | h7_adb_japan_scholarship.txt | extra_rule |  | rule_dual_citizenship | không | other |
| 3 | h7_adb_japan_scholarship.txt | extra_rule |  | rule_enrolled | không | previous_level_graduated |
| 3 | h7_adb_japan_scholarship.txt | extra_rule |  | rule_work_experience | không | work_experience |
| 3 | h7_adb_japan_scholarship.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: age_35, age_waiver |
| 3 | h8_erasmus_mundus_eimas.txt | missing_rule | field |  | có | other |
| 3 | h8_erasmus_mundus_eimas.txt | missing_rule | other_field_exception |  | có | other |
| 3 | h8_erasmus_mundus_eimas.txt | missing_rule | grade |  | có | gpa |
| 3 | h8_erasmus_mundus_eimas.txt | extra_rule |  | rule_citizenship | không | citizenship |
| 3 | h8_erasmus_mundus_eimas.txt | wrong_logic |  |  | không | Nhóm OR thiếu hoặc khác cấu trúc: field, other_field_exception |
