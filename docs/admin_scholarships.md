# Thêm học bổng (dành cho admin)

Admin dùng lệnh, không có giao diện. Sinh viên chỉ thấy học bổng đã duyệt trong `data/catalog/approved.json`.

## Cách dùng

```powershell
# Cài thư viện đọc PDF, chỉ một lần
.\.venv\Scripts\python.exe -m pip install pypdf

# 1. Thêm từ link, hoặc từ file .txt / .pdf / .html
.\.venv\Scripts\python.exe -m scholarship_admin add --url https://example.org/scholarship --id ten-ngan
.\.venv\Scripts\python.exe -m scholarship_admin add --file D:\tai-lieu\gks.pdf --pages 12-16 --id gks-2026 --focus "chương trình thạc sĩ" --source-url https://example.org/gks.pdf

# 2. Xem luật cạnh đoạn nguồn (bản ngắn; thêm --full để in cả đoạn nguồn, hoặc mở review.md)
.\.venv\Scripts\python.exe -m scholarship_admin show gks-2026

# 3. Duyệt. Còn điểm cần xem thì phải đọc rồi thêm --accept-warnings
.\.venv\Scripts\python.exe -m scholarship_admin approve gks-2026

.\.venv\Scripts\python.exe -m scholarship_admin approve ma-1 ma-2 ma-3 --accept-warnings   # duyệt nhiều mã một lần

# 4. Sửa nhanh
.\.venv\Scripts\python.exe -m scholarship_admin rule gks-2026 MA_LUAT --manual   # để người xác nhận
.\.venv\Scripts\python.exe -m scholarship_admin rule gks-2026 MA_LUAT --delete   # xóa luật thừa
.\.venv\Scripts\python.exe -m scholarship_admin rule gks-2026 MA_LUAT --text "Câu mới"   # chỉ sửa câu chữ sinh viên đọc
.\.venv\Scripts\python.exe -m scholarship_admin set gks-2026 --name "..." --provider "..." --country "..." --deadline 06/10/2026 --level master --funding full
.\.venv\Scripts\python.exe -m scholarship_admin set gks-2026 --milestone "15/01/2027=Nộp hồ sơ vào trường" --milestone "01/02/2027=Gửi giấy tờ"   # mốc ngoài hạn chính
.\.venv\Scripts\python.exe -m scholarship_admin set gks-2026 --intro "Học bổng của ai, cho ai, kéo dài bao lâu" --benefits "Học phí: trả thẳng cho trường; Vé máy bay: một lượt đi và về"
.\.venv\Scripts\python.exe -m scholarship_admin set gks-2026 --not-covered "Visa: nguồn không nói rõ, hỏi trường" --steps "Nộp hồ sơ vào trường; Nộp đơn học bổng" --terms "UCAS: cổng nộp đơn đại học của Anh" --info-sources "https://..."
# Các ý cách nhau bằng "; ". Phần trước dấu ": " được in đậm. Phần nào để trống thì website tự ẩn.

# Khác
.\.venv\Scripts\python.exe -m scholarship_admin list
.\.venv\Scripts\python.exe -m scholarship_admin withdraw gks-2026
```

## Đưa lên website

Website dùng database riêng. Sau khi duyệt, chạy trong thư mục `backend` của website:

```powershell
.\.venv\Scripts\python.exe -m app.import_scholarships --file D:\thanhtuyen\agents\data\catalog\approved.json
```

Website bắt buộc có tên, đơn vị, quốc gia, hạn nộp, bậc học và loại tài trợ. Sửa luật hoặc nhập thêm thông tin thì phải `approve` lại rồi chạy lệnh trên lần nữa.

## Học bổng do sinh viên gửi

Sinh viên bấm **Đề xuất học bổng** trên website và gửi link hoặc PDF. Website gọi `add --submitted` chạy nền, tạo bản nháp có mã `sv-...`. Không có gì lên website trước khi bạn duyệt.

```powershell
.\.venv\Scripts\python.exe -m scholarship_admin list                    # tìm dòng "SINH VIÊN GỬI"
.\.venv\Scripts\python.exe -m scholarship_admin show sv-1a2b3c4d       # mục đầu là độ tin cậy của nguồn
.\.venv\Scripts\python.exe -m scholarship_admin approve sv-1a2b3c4d --source-checked --accept-warnings
.\.venv\Scripts\python.exe -m scholarship_admin reject sv-1a2b3c4d --reason "Không tìm thấy trang chính thức của đơn vị cấp"
```

Độ tin cậy dựa trên tên miền và các câu trong trang: đòi trả tiền để nhận học bổng, cam kết đỗ, hỏi thông tin ngân hàng, email miễn phí... Đây chỉ là gợi ý. "Nguồn chính thức" không chứng minh học bổng là thật, nên trước khi dùng `--source-checked` phải tự vào trang của đơn vị cấp để xem.

## Các bước bên trong

1. Đọc nguồn, bỏ menu, chân trang và dòng lặp, chia thành dòng có đánh số.
2. Gemini chọn số dòng liên quan. Python chép nguyên văn các dòng đó thành văn bản có nhãn. Tiêu đề kiểu "Không đủ điều kiện nếu:" được chép vào từng gạch đầu dòng bên dưới để không mất ý phủ định. File đã viết theo nhãn như `dataset/*.txt` bỏ qua bước này.
3. Trích thông tin chung (tên, quốc gia, hạn nộp) và luật.
4. Python kiểm tra luật. Critic chạy thêm khi có từ hai câu chứa "hoặc", "trừ", "nếu"... trở lên. Đổi bằng `--critic always` hoặc `--critic never`.
5. Lưu bản nháp trong `data/catalog/drafts/<mã>/`: `draft.json`, `review.md`, `source.txt`.

## Khi duyệt

- So mục "Văn bản đã chọn" với `source.txt` để chắc không có điều kiện nào bị bỏ ở bước chọn dòng. Các bước sau không thấy phần bị bỏ.
- Mỗi điều kiện có hai dòng: nguồn nói gì, và dấu → là Python sẽ kiểm tra gì. Hai dòng ngược nghĩa nhau thì luật sai.
- Sai nhỏ thì dùng lệnh `rule`. Sửa phức tạp hơn thì sửa trực tiếp trong `draft.json`, phần `extraction` hoặc `scholarship`, rồi chạy `show` lại. Không sửa phần `document`.
- Không duyệt được nếu trích dẫn không có trong văn bản, cây điều kiện hỏng, thiếu tên, hoặc luật bắt buộc sinh viên phải thuộc một diện vốn để loại trừ. Không có cờ nào bỏ qua được các lỗi này.
- Chạy `add --replace` để trích lại. Bản đã duyệt vẫn giữ cho tới khi duyệt bản mới.

Trích dẫn tiếng nước ngoài được dịch sang tiếng Việt (`quote_translations` trong `draft.json`). Website hiện bản dịch kèm nguyên văn; luật vẫn được kiểm tra với nguyên văn.

## Giới hạn

- Chỉ đọc đúng một trang hoặc một file; không tự mở các link con. Điều kiện nằm ở nhiều trang thì chép chung vào một file `.txt`.
- Không đọc được trang cần JavaScript, đăng nhập hoặc chặn truy cập tự động, và PDF dạng ảnh quét.
- Chỉ nhận link công khai; địa chỉ nội bộ bị từ chối.
- Bước chọn dòng chưa được đánh giá. Số liệu trong `experiments/` đo trên bản tóm tắt, không phải văn bản web.
- Không tự kiểm tra cập nhật. Phần trích luật dùng chung code đã khóa trong `experiments/`.
