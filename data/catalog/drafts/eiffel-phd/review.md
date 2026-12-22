# France Excellence Eiffel Scholarship – PhD component

Bộ Châu Âu và Ngoại giao Pháp; Campus France | Pháp | Hạn: 06/01/2027
Nguồn: https://www.campusfrance.org/en/france-excellence-eiffel-scholarship-program

## Phải sửa trước khi duyệt (0)

Không có.

## Nên đọc lại (0)

Không có.

## Điều kiện

- Dự tuyển bậc tiến sĩ
  → Bậc học của chương trình dự tuyển = phd  [rule_target_degree]
- Không mang quốc tịch Pháp, kể cả khi có hai quốc tịch
  → Không được: Có quốc tịch nước cấp học bổng, kể cả khi đó là một trong hai quốc tịch  [rule_has_host_country_nationality]
- Không quá 35 tuổi ở bậc tiến sĩ
  → Tuổi tròn năm, là số nguyên ≤ 35  [rule_age]
- Dự tuyển một trong bảy lĩnh vực được quy định
  → Lĩnh vực theo cách phân nhóm riêng của học bổng, chỉ dùng khi tài liệu liệt kê các nhóm lĩnh vực rộng và không gọi tên ngành cụ thể thuộc biology_health, ecological_transition, mathematics_digital, engineering_sciences, french_history_language_civilization, law_political_science, economics_management  [rule_scholarship_field_area]
- Hồ sơ do một cơ sở giáo dục đại học Pháp nộp, không tự nộp
  → Phải: Được một cơ sở đào tạo ở nước cấp học bổng nộp hồ sơ hoặc đề cử  [rule_host_institution_nomination]
- Nộp học bổng Eiffel bậc tiến sĩ lần đầu
  → Phải: Nộp chương trình học bổng này lần đầu  [rule_first_application_to_scheme]
- Chỉ cần một trong các mục:
  - Đăng ký suất 12 hoặc 18 tháng
    → Thời lượng suất học bổng đăng ký, tính bằng tháng thuộc 12, 18  [rule_12_18_months]
  - Đạt tất cả:
    - Đăng ký suất 36 tháng
      → Thời lượng suất học bổng đăng ký, tính bằng tháng = 36  [rule_36_months_duration_flag]
    - Chưa học tại Pháp (với suất 36 tháng)
      → Không được: Thuộc diện bị loại trừ do đã học ở nước cấp học bổng  [rule_36_months_not_studied_in_france]
    - Chưa ghi danh ở cơ sở Pháp (với suất 36 tháng)
      → Không được: Đang học hoặc ghi danh tại nước cấp học bổng, không xét bậc học  [rule_36_months_not_enrolled_in_host_country]

## Thông tin khác (không dùng để loại)

- preference: Ưu tiên người đang học ở nước ngoài

## Luật và đoạn nguồn

| Luật | Python kiểm tra | Nguồn ghi |
|---|---|---|
| rule_target_degree | Bậc học của chương trình dự tuyển = phd | Bậc học: Tiến sĩ |
| rule_has_host_country_nationality | Không được: Có quốc tịch nước cấp học bổng, kể cả khi đó là một trong hai quốc tịch | Đối tượng: Ứng viên quốc tế không mang quốc tịch Pháp; người có hai quốc tịch, trong đó có quốc tịch Pháp, không đủ điều kiện. |
| rule_age | Tuổi tròn năm, là số nguyên ≤ 35 | Không quá 35 tuổi ở bậc tiến sĩ. |
| rule_scholarship_field_area | Lĩnh vực theo cách phân nhóm riêng của học bổng, chỉ dùng khi tài liệu liệt kê các nhóm lĩnh vực rộng và không gọi tên ngành cụ thể thuộc biology_health, ecological_transition, mathematics_digital, engineering_sciences, french_history_language_civilization, law_political_science, economics_management | Thuộc một trong bảy lĩnh vực: Sinh học và Sức khỏe; Chuyển đổi sinh thái; Toán học và Công nghệ số; Khoa học kỹ thuật; Lịch sử, ngôn ngữ và văn minh Pháp; Luật và Khoa học chính trị; Kinh tế và Quản lý. |
| rule_host_institution_nomination | Phải: Được một cơ sở đào tạo ở nước cấp học bổng nộp hồ sơ hoặc đề cử | Hồ sơ phải do một cơ sở giáo dục đại học Pháp nộp, ứng viên không tự nộp. |
| rule_first_application_to_scheme | Phải: Nộp chương trình học bổng này lần đầu | Chỉ nhận người nộp lần đầu ở bậc tiến sĩ. |
| rule_preference_studying_abroad | Người xác nhận | Người đang học tại Pháp vẫn được xét ở bậc tiến sĩ, ưu tiên người đang học ở nước ngoài. |
| rule_36_months_duration_flag | Thời lượng suất học bổng đăng ký, tính bằng tháng = 36 | suất 36 tháng chỉ dành cho người chưa học tại Pháp và chưa ghi danh ở cơ sở Pháp. |
| rule_36_months_not_studied_in_france | Không được: Thuộc diện bị loại trừ do đã học ở nước cấp học bổng | suất 36 tháng chỉ dành cho người chưa học tại Pháp và chưa ghi danh ở cơ sở Pháp. |
| rule_36_months_not_enrolled_in_host_country | Không được: Đang học hoặc ghi danh tại nước cấp học bổng, không xét bậc học | suất 36 tháng chỉ dành cho người chưa học tại Pháp và chưa ghi danh ở cơ sở Pháp. |
| rule_12_18_months | Thời lượng suất học bổng đăng ký, tính bằng tháng thuộc 12, 18 | Suất 12 hoặc 18 tháng mở cho mọi ứng viên |

## Văn bản đã chọn từ nguồn

Tên: France Excellence Eiffel Scholarship – PhD component
Đơn vị: Bộ Châu Âu và Ngoại giao Pháp; Campus France quản lý
Quốc gia: Pháp
Bậc học: Tiến sĩ
Quyền lợi: Trợ cấp 2.000 EUR/tháng, hỗ trợ đi lại quốc tế và nội địa, bảo hiểm, tìm chỗ ở và hoạt động văn hóa. Chương trình không chi trả học phí.
Đối tượng: Ứng viên quốc tế không mang quốc tịch Pháp; người có hai quốc tịch, trong đó có quốc tịch Pháp, không đủ điều kiện.
Điều kiện: Không quá 35 tuổi ở bậc tiến sĩ. Thuộc một trong bảy lĩnh vực: Sinh học và Sức khỏe; Chuyển đổi sinh thái; Toán học và Công nghệ số; Khoa học kỹ thuật; Lịch sử, ngôn ngữ và văn minh Pháp; Luật và Khoa học chính trị; Kinh tế và Quản lý. Hồ sơ phải do một cơ sở giáo dục đại học Pháp nộp, ứng viên không tự nộp. Chỉ nhận người nộp lần đầu ở bậc tiến sĩ. Người đang học tại Pháp vẫn được xét ở bậc tiến sĩ, ưu tiên người đang học ở nước ngoài. Suất 12 hoặc 18 tháng mở cho mọi ứng viên; suất 36 tháng chỉ dành cho người chưa học tại Pháp và chưa ghi danh ở cơ sở Pháp.
Hạn: cơ sở Pháp nộp đơn học bổng cho Campus France đến hết 06/01/2027; hạn nội bộ của từng trường sớm hơn.
GPA tối thiểu: Không nêu trong các trang nguồn đã thu thập.
IELTS tối thiểu: Không nêu trong các trang nguồn đã thu thập.
Nguồn: https://www.campusfrance.org/en/france-excellence-eiffel-scholarship-program
Nguồn bổ sung: https://www.campusfrance.org/system/files/medias/documents/2026-10/reglementation_bourse_eiffel_2027_EN.pdf (thời lượng, lĩnh vực); https://www.universite-paris-saclay.fr/en/admission/bourses-et-aides-financieres/eiffel-scholarship-programme (quốc tịch, lần nộp, người đang ở Pháp; trang này ghi mốc sinh sau 31/03/1991)
Thời điểm thu thập: 20/12/2026

Toàn bộ dòng của nguồn nằm trong `source.txt`; kiểm tra xem có điều kiện nào chưa được chọn không.
