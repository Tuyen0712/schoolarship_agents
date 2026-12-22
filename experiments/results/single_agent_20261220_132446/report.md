# Kết quả: single_agent

Model: gemini/gemini-3.5-flash-lite. Số lượt: 1.

Quyết định được tính theo tài liệu đã cung cấp, không xét hạn nộp. Đáp án là bộ luật viết tay, cần được rà soát độc lập trước khi dùng trong báo cáo.

| Tiêu chí | Tổng | complex |
|---|---|---|
| Evidence Grounding | 100.0% | 100.0% |
| Rule Completeness (đúng hoàn toàn) | 92.3% | 92.3% |
| Rule Detection (có nhận ra điều kiện) | 92.3% | 92.3% |
| Rule Precision | 92.3% | 92.3% |
| Rule F1 | 92.3% | 92.3% |
| Đúng toán tử | 100.0% | 100.0% |
| Đúng toán tử và giá trị | 100.0% | 100.0% |
| Logic Accuracy (nhóm OR) | 100.0% | 100.0% |
| Eligibility Accuracy (đúng bậc học) | 100.0% | 100.0% |
| Eligibility Accuracy (mọi cặp) | 100.0% | 100.0% |
| Eligibility Macro-F1 (đúng bậc học) | 100.0% | 100.0% |
| Giữ đúng needs_review | 100.0% | 100.0% |
| needs_review không cần thiết | 0.0% | 0.0% |
| Kết luận đủ nhưng sai (cặp) | 0.0 | 0.0 |
| Kết luận trượt nhưng sai (cặp) | 0.0 | 0.0 |
| Tài liệu trích xuất lỗi | 0.0 | 0.0 |
| Giây mỗi tài liệu | 5.8 | 5.8 |
| Số lần gọi LLM mỗi lượt | 1.0 | 1.0 |
| Token mỗi lượt | 5404.0 | 5404.0 |

## Loại lỗi, cộng qua mọi lượt

| Loại lỗi | Số lỗi | Python tự phát hiện được |
|---|---|---|
| missing_rule | 1 | Không, cần kiểm tra ngữ nghĩa |
| extra_rule | 1 | Không, cần kiểm tra ngữ nghĩa |

Tổng: 0 lỗi Python phát hiện được, 2 lỗi ngữ nghĩa.

## Chi tiết lỗi

| Lượt | Tài liệu | Loại | Luật đáp án | Luật trích | Chi tiết |
|---|---|---|---|---|---|
| 1 | scholarship_8_commonwealth.txt | missing_rule | course_application |  | program_application_submitted |
| 1 | scholarship_8_commonwealth.txt | extra_rule |  | r12 | program_in_eligible_list |
