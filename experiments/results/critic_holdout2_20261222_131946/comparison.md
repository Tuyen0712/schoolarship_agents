# So sánh cấu hình

Bộ dữ liệu: holdout2. Model: gemini/gemini-3.5-flash-lite. Số lượt: 3. Các cấu hình sau bắt đầu từ chính kết quả của cấu hình trước, nên thời gian, token và số lần gọi là số cộng dồn.

| Tiêu chí | single_agent | python_feedback | critic |
|---|---|---|---|
| Evidence Grounding | 100.0% ± 0.0 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Rule Completeness (đúng hoàn toàn) | 47.4% ± 11.5 | 70.2% ± 6.6 | 78.1% ± 1.5 |
| Rule Detection (có nhận ra điều kiện) | 47.4% ± 11.5 | 71.9% ± 8.0 | 79.8% ± 1.5 |
| Rule Precision | 84.0% ± 14.2 | 76.0% ± 10.6 | 70.1% ± 8.4 |
| Rule F1 | 59.5% ± 8.1 | 72.8% ± 7.7 | 73.8% ± 5.5 |
| Đúng toán tử | 100.0% ± 0.0 | 98.3% ± 2.9 | 98.4% ± 2.8 |
| Đúng toán tử và giá trị | 100.0% ± 0.0 | 96.8% ± 2.8 | 96.8% ± 2.8 |
| Logic Accuracy (nhóm OR) | 8.3% ± 14.4 | 20.8% ± 19.1 | 33.3% ± 7.2 |
| Eligibility Accuracy (đúng bậc học) | 38.2% ± 17.5 | 49.3% ± 15.6 | 61.1% ± 1.6 |
| Eligibility Accuracy (mọi cặp) | 47.9% ± 14.7 | 57.3% ± 13.2 | 67.2% ± 1.3 |
| Eligibility Macro-F1 (đúng bậc học) | 29.8% ± 8.4 | 41.6% ± 16.2 | 53.2% ± 2.7 |
| Giữ đúng needs_review | 32.9% ± 17.3 | 44.3% ± 18.1 | 57.6% ± 0.0 |
| needs_review không cần thiết | 3.0% ± 5.2 | 12.1% ± 13.9 | 12.1% ± 13.9 |
| Kết luận đủ nhưng sai (cặp) | 30.7 ± 30.5 | 7.3 ± 12.7 | 0.0 ± 0.0 |
| Kết luận trượt nhưng sai (cặp) | 28.3 ± 19.3 | 40.0 ± 3.0 | 36.0 ± 0.0 |
| Tài liệu LLM trả kết quả hỏng | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Giây mỗi tài liệu, không tính chờ | 8.0 ± 2.5 | 16.6 ± 1.4 | 51.0 ± 2.5 |
| Số lần gọi LLM có trả lời mỗi lượt | 3.0 ± 0.0 | 5.7 ± 0.6 | 19.7 ± 0.6 |
| Token mỗi lượt | 12294.3 ± 828.6 | 29951.0 ± 2861.6 | 104483.0 ± 3711.2 |
| Số lần gọi lại do 429/503 | 0.7 ± 1.2 | 1.0 ± 1.0 | 3.3 ± 1.5 |

## Mỗi bước sửa được gì và làm hỏng gì, cộng qua mọi lượt

| Bước | Lỗi đã sửa | Lỗi mới | Cặp xét sửa đúng | Cặp xét bị làm sai |
|---|---|---|---|---|
| single_agent → python_feedback | 29 | 16 | 33 | 1 |
| python_feedback → critic | 16 | 19 | 34 | 0 |

## Vòng phản hồi kết thúc thế nào

- python_feedback: approved 7, unchanged 2
- critic: approved 7, max_rounds 1, not_fully_reviewed 1

## Trao đổi giữa các agent, cộng qua mọi lượt

| Thư mục | Nguồn góp ý | Số góp ý | Extractor đồng ý | Extractor từ chối | Đã xong | Critic rút lại | Đã sửa, chưa kiểm lại | Cần người xem |
|---|---|---|---|---|---|---|---|---|
| python_feedback_holdout2_20261222_131636 | python | 55 | 32 | 23 | 0 | 0 | 0 | 0 |
| critic_holdout2_20261222_131946 | critic | 19 | 17 | 2 | 14 | 1 | 3 | 1 |
| critic_holdout2_20261222_131946 | audit | 18 | 6 | 12 | 6 | 12 | 0 | 0 |

`audit` là mâu thuẫn Python tìm thấy trong bảng đối chiếu của Critic. Nhắc câu chưa trích dẫn (`python`) không có kết luận cuối.

## Lỗi lan truyền và trả lời hời hợt: critic, cộng qua mọi lượt

| Số đo | Số lần |
|---|---|
| Lỗi lan truyền: lỗi mới nhưng Critic vẫn duyệt | 15 |
| Lỗi lan truyền: điều kiện còn thiếu dù góp ý đúng chỗ đã bị rút lại | 4 |
| Lỗi lan truyền: cặp xét sai ở học bổng Critic đã duyệt | 112 |
| Hời hợt: câu Critic bỏ qua khi đọc lần đầu | 0 |
| Hời hợt: câu có 'hoặc' phải đọc lại | 8 |
| Hời hợt: điều kiện Critic quên đối chiếu | 0 |
| Hời hợt: Extractor không trả lời | 0 |
| Hời hợt: từ chối không có trích dẫn thật | 0 |
| Hời hợt: nói đã sửa nhưng bộ luật không đổi | 0 |
| Python không cho Critic đóng góp ý | 1 |
| Luật bị đổi ngoài góp ý | 2 |

## Chi tiết

| Bước | Kết quả | Lượt | Tài liệu | Loại | Điều kiện |
|---|---|---|---|---|---|
| single_agent → python_feedback | đã sửa | 1 | h6_stipendium_hungaricum.txt | đáp án | citizenship |
| single_agent → python_feedback | đã sửa | 1 | h6_stipendium_hungaricum.txt | đáp án | dance_exception |
| single_agent → python_feedback | đã sửa | 1 | h6_stipendium_hungaricum.txt | đáp án | final_year |
| single_agent → python_feedback | đã sửa | 1 | h6_stipendium_hungaricum.txt | đáp án | higher_level_exception |
| single_agent → python_feedback | đã sửa | 1 | h6_stipendium_hungaricum.txt | đáp án | previous_level |
| single_agent → python_feedback | đã sửa | 1 | h6_stipendium_hungaricum.txt | đáp án | same_school_exception |
| single_agent → python_feedback | đã sửa | 1 | h8_erasmus_mundus_eimas.txt | đáp án | exemption |
| single_agent → python_feedback | đã sửa | 1 | h8_erasmus_mundus_eimas.txt | đáp án | ielts |
| single_agent → python_feedback | đã sửa | 2 | h6_stipendium_hungaricum.txt | đáp án | dance_exception |
| single_agent → python_feedback | đã sửa | 2 | h6_stipendium_hungaricum.txt | đáp án | degree |
| single_agent → python_feedback | đã sửa | 2 | h6_stipendium_hungaricum.txt | đáp án | final_year |
| single_agent → python_feedback | đã sửa | 2 | h6_stipendium_hungaricum.txt | đáp án | language |
| single_agent → python_feedback | đã sửa | 2 | h6_stipendium_hungaricum.txt | đáp án | previous_level |
| single_agent → python_feedback | đã sửa | 2 | h6_stipendium_hungaricum.txt | đáp án | same_school_exception |
| single_agent → python_feedback | đã sửa | 2 | h6_stipendium_hungaricum.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: age_18, dance_exception |
| single_agent → python_feedback | đã sửa | 2 | h7_adb_japan_scholarship.txt | đáp án | age_waiver |
| single_agent → python_feedback | đã sửa | 2 | h7_adb_japan_scholarship.txt | đáp án | citizenship |
| single_agent → python_feedback | đã sửa | 2 | h7_adb_japan_scholarship.txt | đáp án | english |
| single_agent → python_feedback | đã sửa | 2 | h7_adb_japan_scholarship.txt | đáp án | no_adb_relation |
| single_agent → python_feedback | đã sửa | 2 | h7_adb_japan_scholarship.txt | đáp án | not_institution_staff |
| single_agent → python_feedback | đã sửa | 2 | h7_adb_japan_scholarship.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: age_35, age_waiver |
| single_agent → python_feedback | đã sửa | 2 | h8_erasmus_mundus_eimas.txt | đáp án | exemption |
| single_agent → python_feedback | đã sửa | 2 | h8_erasmus_mundus_eimas.txt | đáp án | ielts |
| single_agent → python_feedback | đã sửa | 2 | h8_erasmus_mundus_eimas.txt | đáp án | toefl |
| single_agent → python_feedback | đã sửa | 3 | h6_stipendium_hungaricum.txt | đáp án | citizenship |
| single_agent → python_feedback | đã sửa | 3 | h6_stipendium_hungaricum.txt | đáp án | dance_exception |
| single_agent → python_feedback | đã sửa | 3 | h6_stipendium_hungaricum.txt | đáp án | previous_level |
| single_agent → python_feedback | đã sửa | 3 | h6_stipendium_hungaricum.txt | đáp án | same_school_exception |
| single_agent → python_feedback | đã sửa | 3 | h6_stipendium_hungaricum.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: age_18, dance_exception |
| single_agent → python_feedback | lỗi mới | 1 | h6_stipendium_hungaricum.txt | extra_rule | bachelor_completed |
| single_agent → python_feedback | lỗi mới | 1 | h6_stipendium_hungaricum.txt | extra_rule | other |
| single_agent → python_feedback | lỗi mới | 1 | h6_stipendium_hungaricum.txt | extra_rule | other |
| single_agent → python_feedback | lỗi mới | 1 | h8_erasmus_mundus_eimas.txt | wrong_logic | Nhóm OR không có trong đáp án: exemption, ielts |
| single_agent → python_feedback | lỗi mới | 2 | h6_stipendium_hungaricum.txt | extra_rule | previous_level_graduated |
| single_agent → python_feedback | lỗi mới | 2 | h8_erasmus_mundus_eimas.txt | extra_rule | other |
| single_agent → python_feedback | lỗi mới | 2 | h8_erasmus_mundus_eimas.txt | extra_rule | other |
| single_agent → python_feedback | lỗi mới | 2 | h8_erasmus_mundus_eimas.txt | wrong_logic | Nhóm OR không có trong đáp án: exemption, extra, ielts, toefl |
| single_agent → python_feedback | lỗi mới | 3 | h6_stipendium_hungaricum.txt | extra_rule | admission_offer |
| single_agent → python_feedback | lỗi mới | 3 | h6_stipendium_hungaricum.txt | extra_rule | current_student_of_host_institution |
| single_agent → python_feedback | lỗi mới | 3 | h6_stipendium_hungaricum.txt | extra_rule | other |
| single_agent → python_feedback | lỗi mới | 3 | h6_stipendium_hungaricum.txt | extra_rule | other |
| single_agent → python_feedback | lỗi mới | 3 | h6_stipendium_hungaricum.txt | extra_rule | other |
| single_agent → python_feedback | lỗi mới | 3 | h6_stipendium_hungaricum.txt | extra_rule | other |
| single_agent → python_feedback | lỗi mới | 3 | h6_stipendium_hungaricum.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, extra, extra, same_school_exception |
| single_agent → python_feedback | lỗi mới | 3 | h6_stipendium_hungaricum.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, previous_level |
| python_feedback → critic | đã sửa | 1 | h7_adb_japan_scholarship.txt | đáp án | age_waiver |
| python_feedback → critic | đã sửa | 1 | h7_adb_japan_scholarship.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: age_35, age_waiver |
| python_feedback → critic | đã sửa | 1 | h8_erasmus_mundus_eimas.txt | đáp án | cambridge |
| python_feedback → critic | đã sửa | 1 | h8_erasmus_mundus_eimas.txt | đáp án | field |
| python_feedback → critic | đã sửa | 1 | h8_erasmus_mundus_eimas.txt | đáp án | final_year |
| python_feedback → critic | đã sửa | 1 | h8_erasmus_mundus_eimas.txt | đáp án | grade |
| python_feedback → critic | đã sửa | 1 | h8_erasmus_mundus_eimas.txt | đáp án | toefl |
| python_feedback → critic | đã sửa | 1 | h8_erasmus_mundus_eimas.txt | wrong_logic | Nhóm OR không có trong đáp án: exemption, ielts |
| python_feedback → critic | đã sửa | 1 | h8_erasmus_mundus_eimas.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: bachelor, final_year |
| python_feedback → critic | đã sửa | 2 | h8_erasmus_mundus_eimas.txt | đáp án | final_year |
| python_feedback → critic | đã sửa | 2 | h8_erasmus_mundus_eimas.txt | đáp án | other_field_exception |
| python_feedback → critic | đã sửa | 2 | h8_erasmus_mundus_eimas.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: bachelor, final_year |
| python_feedback → critic | đã sửa | 3 | h6_stipendium_hungaricum.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, previous_level |
| python_feedback → critic | đã sửa | 3 | h7_adb_japan_scholarship.txt | extra_rule | previous_level_graduated |
| python_feedback → critic | đã sửa | 3 | h7_adb_japan_scholarship.txt | đáp án | age_waiver |
| python_feedback → critic | đã sửa | 3 | h7_adb_japan_scholarship.txt | đáp án | not_in_graduate_study |
| python_feedback → critic | lỗi mới | 1 | h8_erasmus_mundus_eimas.txt | extra_rule | english_exemption |
| python_feedback → critic | lỗi mới | 1 | h8_erasmus_mundus_eimas.txt | wrong_logic | Nhóm OR không có trong đáp án: cambridge, exemption, extra, ielts, toefl |
| python_feedback → critic | lỗi mới | 2 | h6_stipendium_hungaricum.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 2 | h6_stipendium_hungaricum.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 2 | h6_stipendium_hungaricum.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 2 | h7_adb_japan_scholarship.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 2 | h7_adb_japan_scholarship.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 2 | h7_adb_japan_scholarship.txt | đáp án | no_developed_dual |
| python_feedback → critic | lỗi mới | 2 | h8_erasmus_mundus_eimas.txt | extra_rule | scholarship_field_area |
| python_feedback → critic | lỗi mới | 2 | h8_erasmus_mundus_eimas.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, other_field_exception |
| python_feedback → critic | lỗi mới | 3 | h6_stipendium_hungaricum.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 3 | h6_stipendium_hungaricum.txt | extra_rule | previous_level_graduated |
| python_feedback → critic | lỗi mới | 3 | h6_stipendium_hungaricum.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, extra, previous_level |
| python_feedback → critic | lỗi mới | 3 | h7_adb_japan_scholarship.txt | extra_rule | age |
| python_feedback → critic | lỗi mới | 3 | h7_adb_japan_scholarship.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 3 | h7_adb_japan_scholarship.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 3 | h7_adb_japan_scholarship.txt | wrong_logic | Nhóm OR không có trong đáp án: age_35, age_waiver, extra |
| python_feedback → critic | lỗi mới | 3 | h8_erasmus_mundus_eimas.txt | extra_rule | other |
| python_feedback → critic | lỗi mới | 3 | h8_erasmus_mundus_eimas.txt | extra_rule | scholarship_field_area |
