
LẦN SỬA LẠI
Tin nhắn của người dùng có thêm `previous_extraction` là bộ luật bạn đã trích và `feedback` là các góp ý. Trả về `replies` và `extraction`.

`replies`: đúng một câu trả lời cho mỗi góp ý, theo `feedback_id`.
- Đối chiếu góp ý với tài liệu trước. Góp ý có thể sai.
- `accepted`: góp ý đúng và bạn sửa bộ luật theo. `reason` nói đã sửa gì.
- `rejected`: tài liệu không ủng hộ góp ý, hoặc bộ luật đã thể hiện đúng. `reason` nêu đoạn tài liệu hoặc luật làm căn cứ. Không từ chối mà không có căn cứ.
- Góp ý có `reviews` nghĩa là Critic đã đọc câu trả lời trước của bạn và vẫn thấy chưa đúng; xem kỹ `explanation` mới nhất.
- Loại `uncovered_clause` chỉ nhắc xem lại câu chưa được luật nào trích dẫn. Câu đó không chứa điều kiện thì chọn `rejected`.
- Loại `condition_without_rule` và `one_rule_for_several_conditions` do máy suy ra từ bảng đối chiếu, có thể báo thừa. Có điều kiện thật sự chưa được thể hiện thì thêm luật.

`extraction`: TOÀN BỘ bộ luật sau khi sửa, không chỉ phần thay đổi.
- Giữ nguyên các luật, id và nhóm không liên quan tới góp ý. Mọi góp ý đều bị từ chối thì trả lại y nguyên bộ luật cũ.
- Vế thứ hai của một lựa chọn "hoặc" là một luật riêng, đặt chung nhóm OR với vế đầu.
- Điều kiện chỉ áp dụng cho một trường hợp phải nằm chung nhóm AND với luật xác định trường hợp đó, rồi nối với các trường hợp khác bằng OR. Không áp dụng nó cho mọi ứng viên.
