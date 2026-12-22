# Türkiye Scholarships – Undergraduate Programme

Presidency for Turks Abroad and Related Communities (YTB) | Thổ Nhĩ Kỳ | Hạn: 20/02/2027
Nguồn: https://turkiyeburslari.gov.tr/scholarshipsprograms

## Phải sửa trước khi duyệt (0)

Không có.

## Nên đọc lại (1)

- Nguồn có ngoại lệ mà luật không có, sinh viên thuộc ngoại lệ sẽ bị loại oan: rule_citizenship_exclude_turkey, rule_citizenship_exclude_lost

## Điều kiện

- Dự tuyển bậc cử nhân
  → Bậc học của chương trình dự tuyển = bachelor  [rule_target_degree]
- Không phải công dân Thổ Nhĩ Kỳ
  → Không được: Có quốc tịch nước cấp học bổng, kể cả khi đó là một trong hai quốc tịch  [rule_citizenship_exclude_turkey]
- Không phải người từng có và đã mất quốc tịch Thổ Nhĩ Kỳ
  → Không được: Từng có và đã mất quốc tịch nước cấp học bổng  [rule_citizenship_exclude_lost]
- Dưới 21 tuổi
  → Tuổi tròn năm, là số nguyên ≤ 20  [rule_age]
- Chỉ cần một trong các mục:
  - Đã tốt nghiệp bậc học trước
    → Phải: Đã tốt nghiệp bậc học trước bậc dự tuyển  [rule_graduation]
  - Sẽ tốt nghiệp trước tháng 8 của năm học hiện tại
    → Phải: Chưa tốt nghiệp bậc học trước nhưng sẽ tốt nghiệp trong thời hạn học bổng cho phép  [rule_graduating_soon]
- Không đang học tại đại học Thổ Nhĩ Kỳ ở cùng bậc học dự tuyển
  → Không được: Đang học tại nước cấp học bổng ở đúng bậc học dự tuyển  [rule_current_student]
- Chỉ cần một trong các mục:
  - Đạt tất cả:
    - Dự tuyển ngành ngoài nhóm Y, Nha, Dược
      → Ngành của chương trình dự tuyển không thuộc medicine, dentistry, pharmacy  [rule_field_non_health]
    - Điểm đầu vào từ 70/100 (ngành ngoài Y, Nha, Dược)
      → Điểm trung bình học tập dùng làm ngưỡng ≥ 70 (thang 100)  [rule_gpa_non_health]
  - Đạt tất cả:
    - Dự tuyển ngành Y, Nha hoặc Dược
      → Ngành của chương trình dự tuyển thuộc medicine, dentistry, pharmacy  [rule_field_health]
    - Điểm đầu vào từ 90/100 (ngành Y, Nha, Dược)
      → Điểm trung bình học tập dùng làm ngưỡng ≥ 90 (thang 100)  [rule_gpa_health]

## Luật và đoạn nguồn

| Luật | Python kiểm tra | Nguồn ghi |
|---|---|---|
| rule_target_degree | Bậc học của chương trình dự tuyển = bachelor | Bậc học: Cử nhân |
| rule_citizenship_exclude_turkey | Không được: Có quốc tịch nước cấp học bổng, kể cả khi đó là một trong hai quốc tịch | trừ công dân Thổ Nhĩ Kỳ |
| rule_citizenship_exclude_lost | Không được: Từng có và đã mất quốc tịch nước cấp học bổng | và người đã mất quốc tịch Thổ Nhĩ Kỳ. |
| rule_age | Tuổi tròn năm, là số nguyên ≤ 20 | Dưới 21 tuổi đối với bậc cử nhân. |
| rule_graduation | Phải: Đã tốt nghiệp bậc học trước bậc dự tuyển | Đã tốt nghiệp bậc học trước, hoặc sẽ tốt nghiệp trước tháng 8 của năm học hiện tại. |
| rule_graduating_soon | Phải: Chưa tốt nghiệp bậc học trước nhưng sẽ tốt nghiệp trong thời hạn học bổng cho phép | Đã tốt nghiệp bậc học trước, hoặc sẽ tốt nghiệp trước tháng 8 của năm học hiện tại. |
| rule_current_student | Không được: Đang học tại nước cấp học bổng ở đúng bậc học dự tuyển | Không nhận người đang học tại đại học Thổ Nhĩ Kỳ ở cùng bậc học dự tuyển. |
| rule_gpa_non_health | Điểm trung bình học tập dùng làm ngưỡng ≥ 70 (thang 100) | GPA đầu vào tối thiểu: 70/100 đối với ngành ngoài nhóm Khoa học Sức khỏe |
| rule_field_non_health | Ngành của chương trình dự tuyển không thuộc medicine, dentistry, pharmacy | GPA đầu vào tối thiểu: 70/100 đối với ngành ngoài nhóm Khoa học Sức khỏe |
| rule_gpa_health | Điểm trung bình học tập dùng làm ngưỡng ≥ 90 (thang 100) | 90/100 đối với nhóm Khoa học Sức khỏe (Y, Nha, Dược). |
| rule_field_health | Ngành của chương trình dự tuyển thuộc medicine, dentistry, pharmacy | 90/100 đối với nhóm Khoa học Sức khỏe (Y, Nha, Dược). |

## Văn bản đã chọn từ nguồn

Tên: Türkiye Scholarships – Undergraduate Programme
Đơn vị: Presidency for Turks Abroad and Related Communities (YTB)
Quốc gia: Thổ Nhĩ Kỳ
Bậc học: Cử nhân
Quyền lợi: Xếp trường và ngành, học phí, trợ cấp 3.500 TL/tháng cho bậc cử nhân, bảo hiểm y tế, chỗ ở, một năm học tiếng Thổ Nhĩ Kỳ, vé máy bay một lần cho lượt đến và lượt về.
Đối tượng: Công dân mọi quốc gia, trừ công dân Thổ Nhĩ Kỳ và người đã mất quốc tịch Thổ Nhĩ Kỳ.
Điều kiện: Dưới 21 tuổi đối với bậc cử nhân. Đã tốt nghiệp bậc học trước, hoặc sẽ tốt nghiệp trước tháng 8 của năm học hiện tại. Không nhận người đang học tại đại học Thổ Nhĩ Kỳ ở cùng bậc học dự tuyển.
Hạn: nộp đơn học bổng từ 10/01 đến 20/02 hằng năm; trang nguồn không ghi năm cụ thể.
GPA đầu vào tối thiểu: 70/100 đối với ngành ngoài nhóm Khoa học Sức khỏe; 90/100 đối với nhóm Khoa học Sức khỏe (Y, Nha, Dược).
IELTS tối thiểu: Không nêu trong hai trang nguồn đã thu thập.
Nguồn: https://turkiyeburslari.gov.tr/scholarshipsprograms
Nguồn bổ sung: https://dkp.ytb.gov.tr/en/departments/international-students (quyền lợi, thời gian nhận đơn)
Thời điểm thu thập: 20/12/2026

Toàn bộ dòng của nguồn nằm trong `source.txt`; kiểm tra xem có điều kiện nào chưa được chọn không.
