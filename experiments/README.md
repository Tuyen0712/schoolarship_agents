# Thí nghiệm: LLM tự trích luật

Thư mục độc lập với baseline hiện tại (Baseline 0, luật viết tay). Không file nào ngoài `experiments/` bị thay đổi.

**Trạng thái:** hệ thống đã khóa (`frozen.json`) sau khi chỉnh trên 10 học bổng phát triển. Bước còn lại là chạy một lần trên bộ đánh giá cuối.

## Đánh giá cuối

`holdout/` có 5 học bổng chưa từng dùng để chỉnh hệ thống, kèm đáp án và 30 hồ sơ giả lập trong `answers.json`. Không agent nào đọc file đáp án.

1. Rà soát `holdout/sources/` với trang nguồn và `holdout/answers.json` trước khi chạy. Sửa xong thì chạy `python -m experiments.freeze --write`.
2. Chạy A, B, C với `--dataset holdout` (lệnh ở cuối phần Cách chạy).
3. Không chỉnh prompt, danh mục hay code theo kết quả này rồi chạy lại. Nếu phải chỉnh thì bộ này thành bộ phát triển và cần học bổng mới khác.

Phạm vi bản tóm tắt, cần nêu trong báo cáo:
- Văn bản do người soạn tóm tắt bằng tiếng Việt, không phải nguyên văn trang nguồn. Đáp án do cùng người soạn.
- Chevening: lược bỏ điều kiện cư trú ở nước nhận ODA, quy chế tị nạn, đang cư trú tại Anh, người làm theo hợp đồng cho Hội đồng Anh, và mốc tốt nghiệp hai năm trước hạn nộp.
- Australia Awards: chỉ giữ nhóm nhà nước và nhóm tư nhân/tổ chức phi chính phủ Việt Nam; lược bỏ tổ chức phi chính phủ quốc tế, nhóm khó khăn, PTE, lý lịch tư pháp và quy định về bậc học đã có.
- GKS: chỉ chương trình thạc sĩ; lược bỏ người từng có quốc tịch Hàn Quốc, học bổng khác của Chính phủ Hàn Quốc và quy định nộp trùng.
- MEXT: chỉ khóa thạc sĩ; lược bỏ thị thực, thời điểm đến, nộp đồng thời chương trình khác và một số trường hợp loại trừ.
- GKS 2026, Australia Awards 2027 và NZUA 2025 đã đóng đơn; dùng để đánh giá việc trích điều kiện, không phải để khuyên nộp.
- Mọi học bổng trong bộ này đều có điều kiện cần người xác nhận, nên đáp án không có kết luận `eligible`. Các số về "kết luận đủ nhưng sai" chỉ đo việc hệ thống kết luận đủ quá sớm.

## Bộ đánh giá thứ hai (holdout2)

Sau khi đã xem lỗi trên `holdout/`, bộ đó không còn là dữ liệu chưa thấy. `holdout2/` có 3 học bổng mới, soạn ngày 22/12/2026 trước khi chạy bất kỳ cấu hình nào trên chúng và trước khi viết cải tiến cho Critic: Stipendium Hungaricum, ADB–Japan Scholarship Program và Erasmus Mundus EIMAS. Kèm 38 hồ sơ giả lập: 30 hồ sơ của bộ trước, bổ sung các trường mới, và 8 hồ sơ cho các ngưỡng mới.

1. Rà soát `holdout2/sources/` với trang nguồn và `holdout2/answers.json`.
2. Khóa: `python -m experiments.freeze --dataset holdout2 --write`. `rule_extractor` từ chối chạy `--dataset holdout2` khi bộ này chưa khóa hoặc đã đổi sau khi khóa, và lệnh khóa không ghi đè bản khóa cũ.
3. Chạy A, B, S, C với `--dataset holdout2`. Mọi cải tiến về sau chỉ được chỉnh trên `dataset/` và `holdout/`, rồi chạy trên `holdout2/` đúng một lần.

Phạm vi bản tóm tắt:
- Stipendium Hungaricum: chỉ cử nhân và thạc sĩ toàn khóa qua Bộ Giáo dục và Đào tạo. Lược bỏ: thạc sĩ một chu kỳ, tiến sĩ và quy định không nộp cùng lúc nhóm cử nhân/thạc sĩ với tiến sĩ, học bán phần (trao đổi), khóa dự bị tiếng Hungary, năm nền tảng, khóa chuyên khoa sau đại học, người không quốc tịch hoặc tị nạn, người không nhập học ở các đợt trước, danh sách giấy tờ (đơn, ảnh, thư động lực, bản dịch, hộ chiếu, cam kết) và giấy khám sức khỏe chỉ người trúng tuyển mới cần. Phần giới thiệu chương trình và quyền lợi không đưa vào. Đề cử của Bộ và kỳ thi tuyển của trường được ghi là quy trình xét chọn, không phải điều kiện nộp.
- ADB–JSP: danh sách nước được nhận không chép vào tài liệu, nên điều kiện quốc tịch cần người xác nhận.
- EIMAS: điều kiện bằng cấp lấy từ trang Erasmus+, điều kiện riêng lấy từ trang của chương trình; danh sách nước được miễn tiếng Anh và bảng quy đổi điểm nằm trong file PDF riêng, nên tài liệu chỉ nhắc tới và đáp án để người xét. Lược bỏ danh sách giấy tờ và cách chấm điểm xét chọn. Không đưa quy định "chưa từng nhận học bổng Erasmus Mundus" vì hai trang nguồn không nêu. Một trang của Đại học Porto ghi dự án EIMAS đã kết thúc, nên chương trình có thể không còn tuyển học bổng; dùng để đo việc trích điều kiện, không phải để khuyên nộp.
- Mỗi học bổng đều có điều kiện cần người xác nhận, nên đáp án chỉ có `ineligible` và `needs_review`.

## Dùng lại kết quả đã trích

- Kết quả trích của Gemini nằm trong `run_*.json` của thư mục A. B và C đọc từ đó, không trích lại. Không xóa hai thư mục trên.
- Chỉ phải chạy lại A khi đổi `extract_rules.md`, `field_catalog.json`, tài liệu hoặc model. Chương trình tự từ chối nếu các phần này không khớp.
- Danh sách điều kiện Critic đọc từ tài liệu được lưu trong `cache/conditions/`, riêng cho từng lượt. Chạy lại C sẽ dùng lại; thời gian và token cũ vẫn được tính vào chi phí. Muốn đọc lại từ đầu thì xóa thư mục này.
- Ba lượt khác nhau là có chủ đích, để đo độ ổn định. Mọi cấu hình bắt đầu từ cùng ba lượt đó.

## Các cấu hình

| Cấu hình | Tên thư mục | Cách làm | Số lần gọi LLM thêm cho mỗi tài liệu |
|---|---|---|---|
| A | `single_agent` | Extractor trích một lần | 1 |
| B | `python_feedback` | Lấy kết quả A, Python báo lỗi, Extractor sửa, tối đa 2 vòng | 0-4 |
| C | `critic` | Lấy kết quả B, Critic Agent đối chiếu với tài liệu, Extractor sửa, tối đa 2 vòng | thường 2-5, nhiều nhất 10 |
| S | `self_review` | Đối chứng của C: lấy kết quả B, chính Extractor tự đọc lại và tự soát, rồi sửa, tối đa 2 vòng | như C |

- B bắt đầu từ chính kết quả của A, C từ chính kết quả của B. Nhờ vậy khác biệt giữa hai cấu hình là do vòng phản hồi, không phải do lần trích khác nhau. Chi phí được cộng dồn khi chấm.
- Python chỉ báo lỗi chắc chắn (trích dẫn không có thật, giá trị hỏng, thang điểm tự thêm, cây điều kiện hỏng) và nhắc mỗi câu chưa được trích dẫn một lần.
- Critic làm hai bước. Bước đọc độc lập chỉ có tài liệu: phân loại từng câu và tách điều kiện. Bước đối chiếu mới có bộ luật, và phải ghi luật thể hiện từng điều kiện. Câu bị bỏ qua, chưa tách "hoặc" hoặc điều kiện quên đối chiếu được hỏi lại một lần.
- Critic không được xem phần mô tả của luật, vì mô tả hay chép lại cả câu. Góp ý không có trích dẫn nguyên văn trong tài liệu bị Python loại.
- Python soát bảng đối chiếu (nguồn `audit`), chỉ với các câu là điều kiện bắt buộc.
- Bản sửa có thêm lỗi chắc chắn thì Python nêu lỗi và cho Extractor sửa lại một lần. Vẫn hỏng thì bỏ, giữ bản cũ.

## Cấu hình đối chứng S: có cần agent thứ hai không?

C gọi LLM nhiều hơn B. S trả lời câu hỏi: C tốt hơn là nhờ có agent thứ hai đọc độc lập, hay chỉ nhờ gọi thêm?

- S giống C ở mọi điểm: bắt đầu từ cùng kết quả B, cùng các bước đọc, đối chiếu và sửa, cùng nội dung yêu cầu, cùng schema, cùng kiểm tra của Python và bộ điều phối, cùng số vòng tối đa.
- Khác biệt duy nhất là ai đọc và soát. Ở C, Critic là một cuộc trò chuyện mới, chưa thấy bộ luật khi đọc. Ở S, Extractor đọc và soát ngay trong cuộc trò chuyện nó đã trích: tin nhắn hệ thống của Extractor, tài liệu, câu trả lời của chính nó, rồi mới đến yêu cầu.
- Prompt của S (`prompts/self_*.md`, `prompts/revise_self_review.md`) chép từ prompt của Critic, chỉ đổi câu mở đầu nêu vai trò và câu nói danh sách điều kiện được lập trước khi nhìn bộ luật. `test_refine.py` kiểm tra điều này.
- Góp ý của S có nguồn `self`. Bản đọc của S được lưu riêng trong `cache/conditions_self/`.
- S được thêm sau đánh giá cuối. Prompt và cách chạy của B và C không đổi (hash prompt trong `manifest.json` của các thư mục cũ vẫn khớp). S không được chỉnh theo kết quả holdout, nên chạy S trên holdout vẫn là một lần đánh giá chưa nhìn trước. Lệnh `freeze` sẽ báo `refine.py`, `compare.py` và các prompt mới đã đổi sau khi khóa vì lý do này.

## Trao đổi giữa hai agent

- Bộ điều phối là code Python (`refine_extraction`), không phải LLM: quyết định gọi ai, chuyển góp ý nào và khi nào dừng.
- Mỗi góp ý có mã riêng. Extractor trả lời `accepted` hoặc `rejected`, kèm lý do. Vòng sau Critic đọc lý do và kết luận `resolved`, `withdrawn` hoặc `still_open`.
- Python không cho Critic đóng góp ý khi: từ chối không kèm trích dẫn thật; nói đã sửa nhưng bộ luật không đổi; hoặc điều kiện chỉ áp dụng cho một trường hợp vẫn chưa có luật. Ghi là `overruled`.
- Luật bị đổi ngoài góp ý được báo cho Critic kiểm tra ở vòng sau.
- Bộ nhớ ngắn hạn là danh sách `discussion` của riêng một tài liệu. Không có bộ nhớ dài hạn giữa các tài liệu, để các lượt chạy độc lập và không phụ thuộc thứ tự.
- Trạng thái cuối: `resolved`, `withdrawn`, `answered` (lời nhắc của Python), `accepted_unverified` (sửa ở vòng cuối, chưa ai kiểm lại), `needs_human` (còn bất đồng hoặc chưa xử lý được).
- Toàn bộ được lưu trong `discussion`, `rounds` và `outcome` của `run_*.json`.

## Thành phần

| File | Vai trò |
|---|---|
| `rule_extractor.py` | Baseline 1, single-agent: mỗi tài liệu một lần gọi LLM, trả về luật và cây AND/OR |
| `prompts/extract_rules.md` | Prompt của Extractor |
| `field_catalog.json` | Danh mục tên trường trung lập, dùng chung cho mọi cấu hình |
| `rule_schema.py` | Định dạng đầu ra chung |
| `refine.py` | Cấu hình B và C: vòng phản hồi |
| `prompts/revise_rules.md`, `prompts/revise_with_critic.md` | Phần thêm cho Extractor khi sửa lại; file thứ hai chỉ dùng ở C |
| `prompts/read_conditions.md`, `prompts/critique_rules.md` | Hai bước của Critic: đọc độc lập và đối chiếu |
| `compare.py` | So sánh các cấu hình, đếm lỗi đã sửa, lỗi mới, lỗi lan truyền và trả lời hời hợt |
| `holdout/`, `test_holdout.py` | Bộ đánh giá cuối và kiểm tra đáp án |
| `holdout2/`, `test_holdout2.py` | Bộ đánh giá thứ hai, soạn sau khi đã xem lỗi trên `holdout/` |
| `freeze.py`, `frozen.json` | Ghi và kiểm tra phiên bản đã khóa |
| `evaluate.py` | Chấm điểm và phân loại lỗi, không gọi LLM |
| `field_map.json` | Nối tên trung lập với đáp án và hồ sơ; chỉ bộ chấm điểm được đọc |
| `llm_retry.py` | Chờ và gọi lại khi máy chủ báo 429/503; dùng chung cho mọi agent |
| `python_checks.py` | Kiểm tra trích dẫn, giá trị, cây và câu chưa được trích dẫn; không dùng LLM hay đáp án |
| `test_evaluate.py`, `test_retry.py`, `test_refine.py` | Kiểm tra bộ chấm điểm, phần thử lại và vòng phản hồi, không gọi mạng |

Không agent nào đọc `data/rules/`, `field_map.json` hoặc hồ sơ sinh viên. Không dùng các bảng câu nguồn trong `validation.py`, vì chúng chứa đáp án.

## Cách chạy

```powershell
# 1. Kiểm tra bộ chấm điểm, không gọi LLM
.\.venv\Scripts\python.exe -m unittest experiments.test_evaluate experiments.test_retry experiments.test_refine experiments.test_holdout experiments.test_holdout2

# 2. Thử một tài liệu: 1 lần gọi LLM
.\.venv\Scripts\python.exe -m experiments.rule_extractor --source scholarship_8_commonwealth.txt

# 3. Chạy đủ: 10 tài liệu x 3 lượt = 30 lần gọi LLM
.\.venv\Scripts\python.exe -m experiments.rule_extractor --runs 3

# 4. Nếu dừng giữa chừng: chạy tiếp đúng phần còn thiếu
.\.venv\Scripts\python.exe -m experiments.rule_extractor --resume experiments\results\TEN_THU_MUC

# 5. Chấm điểm thư mục vừa tạo
.\.venv\Scripts\python.exe -m experiments.evaluate experiments\results\TEN_THU_MUC

# 6. Cấu hình B từ kết quả A, rồi cấu hình C từ kết quả B
.\.venv\Scripts\python.exe -m experiments.refine --mode python --from experiments\results\THU_MUC_A
.\.venv\Scripts\python.exe -m experiments.refine --mode critic --from experiments\results\THU_MUC_B

# 7. So sánh
.\.venv\Scripts\python.exe -m experiments.compare experiments\results\THU_MUC_A experiments\results\THU_MUC_B experiments\results\THU_MUC_C

# 8. Cấu hình đối chứng S, từ cùng thư mục B mà C đã dùng, rồi so sánh
.\.venv\Scripts\python.exe -m experiments.refine --mode self --from experiments\results\THU_MUC_B
.\.venv\Scripts\python.exe -m experiments.compare experiments\results\THU_MUC_A experiments\results\THU_MUC_B experiments\results\THU_MUC_S
```

```powershell
# 9. Đánh giá cuối trên học bổng chưa từng thấy
.\.venv\Scripts\python.exe -m experiments.freeze
.\.venv\Scripts\python.exe -m experiments.rule_extractor --dataset holdout --runs 3 --delay 1
.\.venv\Scripts\python.exe -m experiments.refine --mode python --delay 1 --from experiments\results\THU_MUC_A
.\.venv\Scripts\python.exe -m experiments.refine --mode critic --delay 1 --from experiments\results\THU_MUC_B
.\.venv\Scripts\python.exe -m experiments.compare experiments\results\THU_MUC_A experiments\results\THU_MUC_B experiments\results\THU_MUC_C
```

`refine.py` cũng có `--resume` và cách chờ 429/503 như bước 4.

Mỗi lần chạy tạo thư mục mới và lưu sau từng tài liệu. Kết quả chấm gồm `report.md` và `report.json`.

## Khi Gemini báo 429 hoặc 503

- Tự chờ 20, 40, 80, 160, 180 giây rồi gọi lại đúng tài liệu đó, tối đa 5 lần. Nếu Gemini yêu cầu chờ lâu hơn thì làm theo. Đổi bằng `--max-retries` và `--retry-wait`.
- Giữa hai tài liệu nghỉ 5 giây, đổi bằng `--delay`.
- Hai tài liệu liên tiếp vẫn lỗi sau khi chờ, hoặc Gemini yêu cầu chờ hơn 10 phút, thì chương trình dừng và in lệnh `--resume`.
- `--resume` giữ các kết quả đã có, kể cả kết quả LLM trả sai. Chỉ gọi lại tài liệu chưa có câu trả lời do lỗi máy chủ hoặc lỗi API.
- Không chạy tiếp được nếu prompt, danh mục trường hoặc tài liệu đã đổi, để không trộn hai phiên bản.
- Khi chấm, lỗi máy chủ bị loại khỏi điểm thay vì tính là bỏ sót. Nếu còn thiếu, `report.md` ghi CHƯA ĐỦ DỮ LIỆU.

## Cách tính

Mỗi luật trích được ghép một-một với luật đáp án cùng tên trường.

| Tiêu chí | Công thức |
|---|---|
| Evidence Grounding | Số quote có nguyên văn trong tài liệu / tổng quote |
| Rule Completeness | Số điều kiện bắt buộc đúng trường, toán tử, giá trị / tổng điều kiện bắt buộc trong đáp án |
| Rule Detection | Số điều kiện bắt buộc được nhận ra, kể cả sai giá trị / tổng điều kiện bắt buộc |
| Rule Precision | Số luật bắt buộc đúng / tổng luật bắt buộc LLM trích |
| Logic Accuracy | Số nhóm OR đúng cấu trúc / tổng nhóm OR trong đáp án |
| Eligibility Accuracy | Số cặp có kết luận trùng đáp án / tổng cặp; số chính chỉ tính cặp đúng bậc học |
| Giữ đúng needs_review | Số cặp đáp án là needs_review được giữ nguyên / tổng cặp needs_review trong đáp án |

- Điều kiện đáp án để người xét (`manual`) được tính đúng khi LLM nhận ra trường đó và không tự đặt ngưỡng. Nếu LLM đặt ngưỡng, khoảng hoặc danh sách cụ thể thì bị tính là `over_interpretation`, và quyết định dùng chính luật của LLM. Trường đúng/sai không bị tính lỗi này.
- GPA không có thang trong tài liệu thì `gpa_scale` để null. Tự thêm thang là lỗi `invented_scale`.
- Luật có quote không có trong tài liệu là unknown. Cây điều kiện hỏng thì mọi cặp là needs_review.
- Quyết định là "đủ điều kiện theo tài liệu", không xét hạn nộp. Vì vậy số liệu không so trực tiếp được với `baseline_results.json`.
- Nhiều luật loại trừ cùng trường nối bằng AND được coi như một danh sách; `minimum` và `maximum` cùng trường nối bằng AND được coi như một khoảng.
- Lỗi được chia thành nhóm Python phát hiện được và nhóm cần kiểm tra ngữ nghĩa. Điều kiện bị sót thuộc nhóm đầu khi câu chứa nó chưa được luật nào trích dẫn. Nhóm thứ hai là phần dành cho Critic Agent.
- Kiểm tra câu chưa được trích dẫn chỉ là cảnh báo, có thể báo thừa. `report.md` ghi số cảnh báo chỉ đúng chỗ.

## Giới hạn

- Đáp án do cùng nguồn soạn với tài liệu tóm tắt, chưa được gán nhãn độc lập.
- 10 học bổng là ít; kết quả chỉ để tìm hạn chế, chưa đủ để kết luận.
- Danh mục trường phiên bản 1.3 và bộ chấm điểm đã được làm rõ sau khi xem lỗi của chính 10 học bổng này, nên chúng là bộ phát triển. Đánh giá cuối cần học bổng chưa dùng để chỉnh hệ thống.
- So khớp theo tên trường nên cách diễn đạt hợp lệ nhưng khác đáp án có thể bị tính sai. Cần đọc tay phần Chi tiết lỗi. Nếu chấp nhận một cách viết khác, thêm vào `alternatives` trong `field_map.json` rồi chấm lại, không cần gọi lại LLM.
- Mức độ phức tạp trong `field_map.json` là phân loại ban đầu, nên chốt trước khi xem kết quả.
