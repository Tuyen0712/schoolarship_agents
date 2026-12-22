# Bộ ca kỳ vọng

Cập nhật B1: 28 ca bên dưới đã được chạy qua `tests/test_b1_consistency.py`, cùng 12 kiểm thử bổ sung; **40/40 đạt**. Báo cáo tại `b1_test_report.json`. Không gọi LLM, không đo độ chính xác trên hồ sơ thật; kỳ vọng vẫn cần rà soát độc lập. Phần mô tả “chưa chạy” bên dưới ghi lại trạng thái lúc chuẩn bị ca trước B1.

`baseline_cases.json` gồm 28 ca: 12 đối chiếu luật, 6 logic AND/OR, 6 validation, 4 quyết định tổng thể. Đây là kỳ vọng được soạn trước để người phụ trách rà soát, chưa phải ground truth đã được xác nhận độc lập và chưa phải kết quả kiểm thử.

Các ca rule dùng policy thật và bản trích xuất tĩnh trong `examples/scholarships.json`, không gọi LLM. Chọn học bổng theo tên, lấy file nguồn theo policy, sau đó chọn rule_id và student được khai ngay trong ca. Các ca validation ghi rõ phép kiểm tra và đầu vào; các ca group ghi trạng thái đầu vào và kết quả logic kỳ vọng.

Các ca decision dùng `fixtures/demo.json`: tài liệu, scholarship và policy tổng hợp chỉ có một điều kiện bậc học. coverage_complete=true chỉ thuộc fixture này vì toàn bộ điều kiện của tài liệu DEMO đã được mô hình hóa. Nó không khẳng định học bổng thật đã được bao phủ đầy đủ. policy_overrides trong D04 là thay thế khóa ở cấp policy, không thay file sản xuất.

Khi được phép kiểm thử, cần người phụ trách duyệt kỳ vọng, xây bộ chạy ca, rồi lưu actual riêng với expected. Chưa có runner, chưa có số ca đạt/trượt, accuracy hoặc tỷ lệ loại nhầm. Không ghi giá trị actual bằng cách sao chép expected.

## Ca cho dataset mở rộng

`dataset_cases.json` chứa 28 ca hồ sơ, 24 ca ngưỡng/ngoại lệ/AND-OR cho học bổng 6–10 và 4 ca hồ sơ lỗi. Kỳ vọng viết tay từ tài liệu nguồn trước khi chạy engine, vẫn cần người khác rà soát độc lập. Chạy:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_dataset_cases
```
