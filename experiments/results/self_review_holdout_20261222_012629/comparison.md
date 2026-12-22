# So sánh cấu hình

Bộ dữ liệu: holdout. Model: gemini/gemini-3.5-flash-lite. Số lượt: 3. Các cấu hình sau bắt đầu từ chính kết quả của cấu hình trước, nên thời gian, token và số lần gọi là số cộng dồn.

| Tiêu chí | single_agent | python_feedback | self_review |
|---|---|---|---|
| Evidence Grounding | 99.5% ± 0.9 | 100.0% ± 0.0 | 100.0% ± 0.0 |
| Rule Completeness (đúng hoàn toàn) | 67.9% ± 3.8 | 79.6% ± 1.9 | 83.8% ± 3.3 |
| Rule Detection (có nhận ra điều kiện) | 73.8% ± 2.2 | 80.8% ± 3.1 | 85.0% ± 1.2 |
| Rule Precision | 86.7% ± 2.7 | 91.5% ± 2.1 | 89.7% ± 0.9 |
| Rule F1 | 76.1% ± 3.3 | 85.1% ± 0.4 | 86.6% ± 2.1 |
| Đúng toán tử | 91.8% ± 3.7 | 98.0% ± 3.5 | 98.0% ± 3.5 |
| Đúng toán tử và giá trị | 91.8% ± 3.7 | 98.0% ± 3.5 | 98.0% ± 3.5 |
| Logic Accuracy (nhóm OR) | 28.9% ± 3.9 | 46.7% ± 17.6 | 60.0% ± 6.7 |
| Eligibility Accuracy (đúng bậc học) | 83.3% ± 8.3 | 91.3% ± 4.3 | 93.4% ± 1.2 |
| Eligibility Accuracy (mọi cặp) | 89.3% ± 5.3 | 94.4% ± 2.8 | 95.8% ± 0.8 |
| Eligibility Macro-F1 (đúng bậc học) | 73.2% ± 18.0 | 87.7% ± 5.4 | 90.1% ± 1.7 |
| Giữ đúng needs_review | 81.4% ± 11.1 | 91.3% ± 5.2 | 94.4% ± 2.0 |
| needs_review không cần thiết | 8.8% ± 3.0 | 8.8% ± 3.0 | 10.5% ± 5.3 |
| Kết luận đủ nhưng sai (cặp) | 4.7 ± 8.1 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Kết luận trượt nhưng sai (cặp) | 9.7 ± 1.5 | 6.7 ± 4.0 | 4.3 ± 1.5 |
| Tài liệu LLM trả kết quả hỏng | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Giây mỗi tài liệu, không tính chờ | 4.2 ± 0.5 | 8.6 ± 0.8 | 26.3 ± 3.9 |
| Số lần gọi LLM có trả lời mỗi lượt | 5.0 ± 0.0 | 10.0 ± 0.0 | 32.7 ± 2.1 |
| Token mỗi lượt | 23933.3 ± 498.6 | 58892.0 ± 563.5 | 250213.0 ± 19171.5 |
| Số lần gọi lại do 429/503 | 0.0 ± 0.0 | 0.0 ± 0.0 | 15.0 ± 2.6 |

## Mỗi bước sửa được gì và làm hỏng gì, cộng qua mọi lượt

| Bước | Lỗi đã sửa | Lỗi mới | Cặp xét sửa đúng | Cặp xét bị làm sai |
|---|---|---|---|---|
| single_agent → python_feedback | 46 | 5 | 23 | 0 |
| python_feedback → self_review | 19 | 7 | 7 | 1 |

## Vòng phản hồi kết thúc thế nào

- python_feedback: approved 12, unchanged 3
- self_review: approved 12, max_rounds 3

## Trao đổi giữa các agent, cộng qua mọi lượt

| Thư mục | Nguồn góp ý | Số góp ý | Extractor đồng ý | Extractor từ chối | Đã xong | Critic rút lại | Đã sửa, chưa kiểm lại | Cần người xem |
|---|---|---|---|---|---|---|---|---|
| python_feedback_holdout_20261220_160040 | python | 37 | 28 | 9 | 12 | 0 | 0 | 0 |
| self_review_holdout_20261222_012629 | self | 12 | 12 | 0 | 11 | 0 | 1 | 0 |
| self_review_holdout_20261222_012629 | audit | 22 | 3 | 19 | 3 | 17 | 0 | 2 |

`audit` là mâu thuẫn Python tìm thấy trong bảng đối chiếu của Critic. Nhắc câu chưa trích dẫn (`python`) không có kết luận cuối.

## Lỗi lan truyền và trả lời hời hợt: self_review, cộng qua mọi lượt

| Số đo | Số lần |
|---|---|
| Lỗi lan truyền: lỗi mới nhưng Critic vẫn duyệt | 5 |
| Lỗi lan truyền: điều kiện còn thiếu dù góp ý đúng chỗ đã bị rút lại | 10 |
| Lỗi lan truyền: cặp xét sai ở học bổng Critic đã duyệt | 14 |
| Hời hợt: câu Critic bỏ qua khi đọc lần đầu | 0 |
| Hời hợt: câu có 'hoặc' phải đọc lại | 58 |
| Hời hợt: điều kiện Critic quên đối chiếu | 0 |
| Hời hợt: Extractor không trả lời | 0 |
| Hời hợt: từ chối không có trích dẫn thật | 2 |
| Hời hợt: nói đã sửa nhưng bộ luật không đổi | 0 |
| Python không cho Critic đóng góp ý | 1 |
| Luật bị đổi ngoài góp ý | 0 |

## Chi tiết

| Bước | Kết quả | Lượt | Tài liệu | Loại | Điều kiện |
|---|---|---|---|---|---|
| single_agent → python_feedback | đã sửa | 1 | h1_chevening.txt | đáp án | citizenship |
| single_agent → python_feedback | đã sửa | 1 | h2_australia_awards_vn.txt | đáp án | gpa_private |
| single_agent → python_feedback | đã sửa | 1 | h2_australia_awards_vn.txt | đáp án | gpa_public |
| single_agent → python_feedback | đã sửa | 1 | h2_australia_awards_vn.txt | invented_scale | Tài liệu không nêu thang điểm 10 |
| single_agent → python_feedback | đã sửa | 1 | h2_australia_awards_vn.txt | invented_scale | Tài liệu không nêu thang điểm 10 |
| single_agent → python_feedback | đã sửa | 1 | h4_mext_research.txt | đáp án | age_exception |
| single_agent → python_feedback | đã sửa | 1 | h4_mext_research.txt | đáp án | bachelor |
| single_agent → python_feedback | đã sửa | 1 | h4_mext_research.txt | đáp án | finish_before_exception |
| single_agent → python_feedback | đã sửa | 1 | h4_mext_research.txt | đáp án | not_enrolled_in_japan |
| single_agent → python_feedback | đã sửa | 1 | h4_mext_research.txt | đáp án | sixteen_years |
| single_agent → python_feedback | đã sửa | 1 | h4_mext_research.txt | đáp án | three_years_exception |
| single_agent → python_feedback | đã sửa | 1 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: age_exception, under_35 |
| single_agent → python_feedback | đã sửa | 1 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: bachelor, sixteen_years |
| single_agent → python_feedback | đã sửa | 1 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: finish_before_exception, not_enrolled_in_japan |
| single_agent → python_feedback | đã sửa | 1 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: no_previous_mext, three_years_exception |
| single_agent → python_feedback | đã sửa | 1 | h5_nzua_vietnam.txt | đáp án | grade_12 |
| single_agent → python_feedback | đã sửa | 1 | h5_nzua_vietnam.txt | invented_scale | Tài liệu không nêu thang điểm 10 |
| single_agent → python_feedback | đã sửa | 2 | h1_chevening.txt | đáp án | citizenship |
| single_agent → python_feedback | đã sửa | 2 | h2_australia_awards_vn.txt | đáp án | gpa_private |
| single_agent → python_feedback | đã sửa | 2 | h2_australia_awards_vn.txt | đáp án | gpa_public |
| single_agent → python_feedback | đã sửa | 2 | h2_australia_awards_vn.txt | invented_scale | Tài liệu không nêu thang điểm 10 |
| single_agent → python_feedback | đã sửa | 2 | h2_australia_awards_vn.txt | invented_scale | Tài liệu không nêu thang điểm 10 |
| single_agent → python_feedback | đã sửa | 2 | h2_australia_awards_vn.txt | ungrounded_quote | Người làm trong khu vực tư nhân hoặc tổ chức phi chính phủ Việt Nam: GPA from 7.0 |
| single_agent → python_feedback | đã sửa | 2 | h5_nzua_vietnam.txt | đáp án | grade_12 |
| single_agent → python_feedback | đã sửa | 2 | h5_nzua_vietnam.txt | invalid_rule | other minimum ['32'] |
| single_agent → python_feedback | đã sửa | 2 | h5_nzua_vietnam.txt | invented_scale | Tài liệu không nêu thang điểm 10 |
| single_agent → python_feedback | đã sửa | 3 | h1_chevening.txt | đáp án | citizenship |
| single_agent → python_feedback | đã sửa | 3 | h2_australia_awards_vn.txt | đáp án | gpa_private |
| single_agent → python_feedback | đã sửa | 3 | h2_australia_awards_vn.txt | đáp án | gpa_public |
| single_agent → python_feedback | đã sửa | 3 | h2_australia_awards_vn.txt | invented_scale | Tài liệu không nêu thang điểm 10 |
| single_agent → python_feedback | đã sửa | 3 | h2_australia_awards_vn.txt | invented_scale | Tài liệu không nêu thang điểm 10 |
| single_agent → python_feedback | đã sửa | 3 | h3_gks_graduate.txt | đáp án | parents_not_korean |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | đáp án | age_exception |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | đáp án | finish_before_exception |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | đáp án | not_enrolled_in_japan |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | đáp án | not_military |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | đáp án | renounce_exception |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | đáp án | sixteen_years |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | đáp án | three_years_exception |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: age_exception, under_35 |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: finish_before_exception, not_enrolled_in_japan |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: no_previous_mext, three_years_exception |
| single_agent → python_feedback | đã sửa | 3 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: not_japanese, renounce_exception |
| single_agent → python_feedback | đã sửa | 3 | h5_nzua_vietnam.txt | đáp án | grade_12 |
| single_agent → python_feedback | đã sửa | 3 | h5_nzua_vietnam.txt | invalid_rule | other minimum ['32'] |
| single_agent → python_feedback | đã sửa | 3 | h5_nzua_vietnam.txt | invented_scale | Tài liệu không nêu thang điểm 10 |
| single_agent → python_feedback | lỗi mới | 1 | h1_chevening.txt | extra_rule | other |
| single_agent → python_feedback | lỗi mới | 1 | h4_mext_research.txt | extra_rule | lost_host_country_citizenship |
| single_agent → python_feedback | lỗi mới | 1 | h4_mext_research.txt | extra_rule | resident_in_home_country |
| single_agent → python_feedback | lỗi mới | 3 | h4_mext_research.txt | extra_rule | other |
| single_agent → python_feedback | lỗi mới | 3 | h4_mext_research.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, sixteen_years |
| python_feedback → self_review | đã sửa | 1 | h1_chevening.txt | đáp án | three_courses |
| python_feedback → self_review | đã sửa | 1 | h3_gks_graduate.txt | đáp án | parents_not_korean |
| python_feedback → self_review | đã sửa | 1 | h3_gks_graduate.txt | đáp án | professor_oda |
| python_feedback → self_review | đã sửa | 1 | h3_gks_graduate.txt | wrong_logic | Nhóm OR không có trong đáp án: under_40, under_45 |
| python_feedback → self_review | đã sửa | 1 | h3_gks_graduate.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: professor_oda, under_40, under_45 |
| python_feedback → self_review | đã sửa | 2 | h1_chevening.txt | đáp án | three_courses |
| python_feedback → self_review | đã sửa | 2 | h3_gks_graduate.txt | đáp án | parents_not_korean |
| python_feedback → self_review | đã sửa | 2 | h3_gks_graduate.txt | đáp án | professor_oda |
| python_feedback → self_review | đã sửa | 2 | h3_gks_graduate.txt | wrong_logic | Nhóm OR không có trong đáp án: under_40, under_45 |
| python_feedback → self_review | đã sửa | 2 | h3_gks_graduate.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: professor_oda, under_40, under_45 |
| python_feedback → self_review | đã sửa | 2 | h4_mext_research.txt | đáp án | age_exception |
| python_feedback → self_review | đã sửa | 2 | h4_mext_research.txt | đáp án | finish_before_exception |
| python_feedback → self_review | đã sửa | 2 | h4_mext_research.txt | đáp án | renounce_exception |
| python_feedback → self_review | đã sửa | 2 | h4_mext_research.txt | đáp án | sixteen_years |
| python_feedback → self_review | đã sửa | 2 | h4_mext_research.txt | đáp án | three_years_exception |
| python_feedback → self_review | đã sửa | 2 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: age_exception, under_35 |
| python_feedback → self_review | đã sửa | 2 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: bachelor, sixteen_years |
| python_feedback → self_review | đã sửa | 2 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: finish_before_exception, not_enrolled_in_japan |
| python_feedback → self_review | đã sửa | 2 | h4_mext_research.txt | wrong_logic | Nhóm OR thiếu hoặc khác cấu trúc: no_previous_mext, three_years_exception |
| python_feedback → self_review | lỗi mới | 2 | h1_chevening.txt | extra_rule | other |
| python_feedback → self_review | lỗi mới | 2 | h1_chevening.txt | extra_rule | other |
| python_feedback → self_review | lỗi mới | 2 | h1_chevening.txt | extra_rule | other |
| python_feedback → self_review | lỗi mới | 2 | h1_chevening.txt | đáp án | no_government_relation |
| python_feedback → self_review | lỗi mới | 2 | h4_mext_research.txt | extra_rule | lived_in_host_country |
| python_feedback → self_review | lỗi mới | 2 | h4_mext_research.txt | wrong_logic | Nhóm OR không có trong đáp án: extra, not_japanese, renounce_exception |
| python_feedback → self_review | lỗi mới | 3 | h1_chevening.txt | extra_rule | other |
