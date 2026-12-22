# Các thay đổi sau lần chạy baseline có 50 needs_review

Chỉ chỉnh file và đọc rà soát; không chạy Python, pipeline, API hoặc kiểm thử. Không có output mới hay số đo độ chính xác mới.

| Điểm cần cải thiện | Đã chỉnh | Giới hạn còn lại |
|---|---|---|
| 1. Hồ sơ chưa theo schema | 10 hồ sơ có current_degree và target_degree riêng, gpa_scale và facts giả lập; đánh dấu data_origin=synthetic | Dữ liệu giả lập, không chứng minh độ chính xác trên sinh viên thật |
| 2. Quá nhiều luật manual | Tăng từ 17 lên 25 luật tự động, còn 48 manual; 8 luật mới về toàn thời gian, thời lượng, chương trình, phạm vi quốc tịch, kinh nghiệm làm việc | Chưa tự động hóa tiêu chí định tính hoặc nguồn thiếu phạm vi; coverage_complete vẫn false cho cả 5 học bổng |
| 3. Validation và lý do quá rộng | Thêm not_provided_by_source, severity, requires_review; giờ/múi giờ được đối chiếu đúng mệnh đề sự kiện; review_reason tường minh, không suy từ expected=null | Parser ngữ nghĩa vẫn chỉ hỗ trợ mẫu xác định; semantic_unverified vẫn cần rà soát |
| 4. Chưa có bằng chứng phân loại | Soạn 28 ca kỳ vọng và fixture DEMO đủ điều kiện để chuẩn bị đối chiếu đủ ba trạng thái | Chưa chạy, chưa có runner, chưa có người duyệt độc lập; chưa có accuracy hoặc tỷ lệ loại nhầm |

## Dữ liệu sinh viên

Xem `dataset/student_profile/README.md`. Các giá trị được chọn đa dạng rồi lưu cố định, không sinh lại mỗi lần chạy. Giữ tên, ngành và điểm có sẵn; khai thang GPA 4 theo giả định của dữ liệu tổng hợp. Không tự bổ sung dữ kiện vào hồ sơ thật.

`degree` và `degree_is_target` cũ chỉ còn được schema chấp nhận khi chuyển đổi; engine không dùng thay target_degree. Thiếu target_degree vẫn unknown dù current_degree đã có giá trị. Câu trả lời false cho một điều kiện boolean khác với null: false có thể không đạt, null là chưa biết.

## Các luật mới được tự động đối chiếu

- NUS và SISGP: hình thức toàn thời gian (`equals true`).
- SISGP: thời lượng (`between [1, 2]`, hai đầu mút đều được tính), không biến khoảng thành chỉ hai giá trị 1 hoặc 2.
- KTH và SISGP: cờ chương trình đủ điều kiện được cung cấp tường minh.
- KTH và Chalmers: cờ quốc tịch ngoài các nhóm khu vực được nguồn chỉ rõ.
- SISGP: cờ có kinh nghiệm làm việc; yêu cầu 3.000 giờ vẫn manual vì phạm vi quốc tịch chưa đầy đủ.

Các cờ này là đầu vào đã khai, không phải kết quả engine tự xác minh danh mục trường/chương trình, quốc tịch hoặc chứng từ. Khi dùng dữ liệu thật cần kiểm tra chúng ở bước thu thập hồ sơ. Engine không tạo các cờ từ highlights.

## Trạng thái và lý do

- `not_provided_by_source`: nguồn không nêu giờ/múi giờ cho mốc đó, output null là đúng; severity=info, requires_review=false.
- `missing`: thông tin vẫn cần cho phép đối chiếu nhưng đang thiếu.
- `requirement_unspecified`: nguồn thực sự không nêu ngưỡng, ví dụ GPA/IELTS đầu vào.
- `manual_assessment`: điều kiện đã nêu nhưng cần đánh giá định tính; không đổi sang unspecified chỉ vì expected=null.
- `source_scope_unverified`: danh sách hoặc phạm vi áp dụng chưa đầy đủ, ví dụ quốc tịch SISGP và số giờ làm việc.
- Một luật manual còn thiếu dữ liệu hồ sơ sẽ giữ cả lý do cần rà soát và student_data_missing.

Mỗi check tách `evidence_validation_status` và `student_validation_status`. Verified ở bằng chứng không có nghĩa sinh viên đã đạt. `evidence_completeness` mô tả bằng chứng của các luật bắt buộc; `assessment_completeness` mô tả phần đã đối chiếu được. Hai nhãn đều có complete/partial/insufficient và không dùng để xếp hạng số.

`validation.requires_review` là yêu cầu xem lại chi tiết trích xuất. `review_blockers.validation_incomplete` chỉ được thêm khi cây bắt buộc còn unknown và có bằng chứng luật bắt buộc chưa xác minh; không lấy thiếu giờ/múi giờ tùy chọn làm lý do chung. Tiêu chí tuyển chọn, gia hạn và nghĩa vụ vẫn được trình bày nhưng không tính vào mức hoàn thiện của điều kiện đầu vào.

## Chưa thể kết luận

Output baseline hiện có được tạo trước lần đổi hồ sơ/bộ luật này. Không sửa summary hay metrics để mô phỏng kết quả mới. Việc thêm fixture eligible chỉ giúp chuẩn bị kiểm tra một tài liệu DEMO đơn giản, không cho phép đặt coverage_complete=true cho các policy thực tế. Xem `data/evaluation/README.md` trước khi xây runner và đo lường sau này.
