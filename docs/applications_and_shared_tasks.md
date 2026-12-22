# Lịch nộp cá nhân và checklist dùng chung — report 3.1

## Ngày cá nhân không phải hạn học bổng

Các luật thời hạn đã đổi student_field từ facts.<tên mốc> sang applications.<mã học bổng>.<mã sự kiện>.submitted_at. Mã học bổng là tên file nguồn bỏ .txt, ví dụ scholarship_4_chalmers. Mã sự kiện giữ rule ID ổn định; application_deadline ở vị trí mã sự kiện chỉ là khóa liên kết mốc, không phải giá trị ngày trong hồ sơ.

Mỗi sự kiện có:

- status: not_started, planned, submitted hoặc null khi chưa khai.
- submitted_at: ngày thực sự đã nộp; không lấy từ ngày dự định hoặc hạn chính thức.
- planned_submission_at: ngày dự định nộp, được lưu riêng.

Ngày nhận YYYY-MM-DD hoặc timestamp ISO có múi giờ. Không tự suy múi giờ cho timestamp không có offset. Chỉ ghi ngày không chứng minh đã đáp ứng giờ chốt; các luật hạn vẫn manual khi phạm vi/giờ/múi giờ chưa được xác minh.

Đã nộp mà thiếu submitted_at là missing. Có submitted_at nhưng trạng thái chưa xác nhận submitted là value_mismatch. not_started/planned là not_submitted, chưa phải fail. Dữ kiện về nộp phí, thư mời và đăng ký chương trình ở các luật khác vẫn được đối chiếu độc lập theo hồ sơ hiện tại; trạng thái kế hoạch không tự làm các điều kiện đó đạt.

Các trường facts ngày cũ không được tự chuyển vì không biết thuộc học bổng/sự kiện nào; validation báo cần nhập lại. Bộ hồ sơ giả lập (nay 28 hồ sơ) đã có lịch nộp giả lập, xem dataset/student_profile/README.md. Ví dụ định dạng tổng hợp nằm ở examples/student_applications.json.

## Checklist có nhãn hiển thị

field và task_id vẫn là khóa kỹ thuật cho máy. action và profile_progress.fields[].label dùng tiếng Việt, ví dụ “Bổ sung trạng thái nộp hồ sơ ứng tuyển…” hoặc “Lập hoặc cập nhật kế hoạch nộp hồ sơ…”. Không hiển thị câu “Bổ sung facts.application_deadline” cho người dùng.

profile_progress thêm bộ đếm not_submitted, phân biệt hồ sơ có khai trạng thái chưa nộp với hồ sơ chưa cung cấp thông tin. Tổng usable + not_submitted + missing + invalid + unverified bằng total. Đây không phải điểm phù hợp hoặc điều kiện để tự bật eligible.

Với cùng mốc, việc xác minh loại hồ sơ, hạn, múi giờ, trạng thái nguồn và các cảnh báo liên quan được gom vào một tác vụ verify_deadline. fields/details giữ các phần cần xem lại. Liên kết mốc dựa vào date_text trong evidence_span, không giả định thứ tự mảng LLM cố định. Nếu không liên kết chắc chắn được, giữ cảnh báo riêng thay vì gán nhầm.

## Việc chung theo học bổng

Report 3.1 thêm policy_tasks ở cấp ngoài cùng. Mỗi mục có task_id, source_file, scholarship_name, task, linked_student_ids, blocking_student_ids và số lượng tương ứng. Một việc coverage được lưu một lần cho một học bổng.

Trong results:

- verification_checklist chỉ còn việc cá nhân, kể cả đánh giá minh chứng của sinh viên do người rà soát thực hiện.
- policy_task_refs tham chiếu việc chung và giữ blocks_current_decision riêng cho cặp sinh viên–học bổng.

Owner và scope là hai khái niệm khác nhau: policy_reviewer có thể làm việc chung hoặc đánh giá cá nhân. Chỉ scope=policy được gộp; assess_student_condition không được gộp giữa các sinh viên. Không sao chép cờ blocking của người này sang người khác.

Recommendation Agent dùng hydrate_policy_tasks để nối việc chung vào đầu vào LLM 2. Tham chiếu thiếu, sai học bổng hoặc sai cờ blocking bị từ chối. Giao diện web nên hiển thị hàng đợi policy chung và hàng đợi cá nhân riêng.

Đánh dấu tác vụ đã xong trong UI không tự đổi trạng thái xét điều kiện. Cần cập nhật nguồn/policy hoặc hồ sơ có căn cứ rồi đánh giá lại những cặp liên quan. Hiện chưa có database/task service tự lưu trạng thái hoàn thành.

## Phạm vi thực hiện

Không gọi LLM/API và không tạo lại baseline_results.json. Đã chạy các test B1 với dữ liệu cục bộ, gồm kiểm tra hợp đồng của 50 cặp và gom 50 tác vụ coverage lặp thành 5 tác vụ chung. Báo cáo kiểm thử nằm ở data/evaluation/applications_test_report.json. Các test lịch sử ngoài nhóm B1 và tương thích API trực tiếp chưa được kiểm tra trong đợt này.
