# Scholarship extractor

**Report 3.1 — lịch nộp và checklist:** ngày đã nộp/ngày dự định được lưu theo từng học bổng và sự kiện; hạn chính thức vẫn thuộc học bổng. Checklist dùng câu tiếng Việt, gộp cảnh báo cùng mốc; policy_tasks được lưu chung, kết quả cá nhân giữ policy_task_refs. Xem [hợp đồng mới và cách chuyển đổi](docs/applications_and_shared_tasks.md). Không gọi API hoặc tạo lại baseline output trong lượt sửa này.

**B1.3/B1.4:** đã thêm quyết định có mã lý do và căn cứ theo AND/OR, kiểm tra tính nhất quán, profile_progress, policy_progress và checklist phân người xử lý. Không suy coverage_complete từ tiến độ. **55 kiểm thử B1 cục bộ đạt**; không gọi API hay tạo lại baseline output. Xem [hợp đồng output và giới hạn](docs/b13_b14.md), [báo cáo kiểm thử](data/evaluation/b13_b14_test_report.json).

**B1.1/B1.2 mới nhất:** target_degree và stage đã có tập giá trị chuẩn; verification_required là boolean và được chuẩn hóa khi stage chưa rõ. Manual rules phải có phân loại lý do. Đã chạy **40 kiểm thử cục bộ B1 đạt**, không gọi LLM/API. Xem [phạm vi thay đổi và giới hạn kiểm thử](docs/b1_consistency.md) và [báo cáo](data/evaluation/b1_test_report.json). Các ghi chú “chưa chạy” bên dưới thuộc những lượt sửa trước; baseline output chưa được tạo lại trong lượt B1.

**Dataset hiện tại:** 28 hồ sơ giả lập, 10 học bổng thật và 1 học bổng giả lập để kiểm thử eligible, 154 luật. `eligible` là đủ điều kiện để được xét, không phải đã được nhận học bổng. Xem [nguồn, dạng luật và điểm cần rà soát](docs/dataset_expansion.md). Số 10 hồ sơ, 5 học bổng, 50 cặp ở các phần bên dưới thuộc phiên bản trước.

**Cập nhật hồ sơ và phân loại validation:** đã tách current_degree/target_degree trong 10 hồ sơ giả lập, bổ sung facts, tăng lên 25 luật tự động/48 manual và chuẩn bị 28 ca kỳ vọng chưa chạy. Xem [mức giải quyết từng vấn đề và giới hạn còn lại](docs/baseline_followup.md). Output hiện có được tạo trước lần sửa này; chưa chạy lại.

**Phiên bản engine/rules v3:** đã tách 73 luật nguyên tử cho 5 học bổng, thêm nhóm AND/OR và validation Python. Xem [hợp đồng luật, trạng thái validation và hướng dẫn chuyển đổi](docs/eligibility_rules_v3.md). Chưa chạy pipeline hoặc kiểm thử bản sửa này; output cũ chưa được tạo lại. Các ghi nhận kiểm thử của phiên bản trước bên dưới không xác nhận v3.

**Hiệu chỉnh KTH/Chalmers:** `stage` cho phép null khi nguồn chưa rõ loại mốc. KTH: 15/01/2027 chưa rõ là hạn tuyển sinh hay học bổng; 01/02/2027 là `supporting_documents`. Mỗi deadline hỗ trợ thêm `application_status`, `verification_required`, `verification_note` (mặc định null để đọc được dữ liệu trước đây). Trạng thái `open`/`closed` chỉ phản ánh nguồn tại thời điểm thu thập, có bằng chứng trong quote của mốc; không xác nhận trạng thái hiện tại và không tự gây kết luận `ineligible`. Chalmers ghi `closed`, yêu cầu xác minh trên trang chính thức. Không có ngày thu thập trong nguồn nên không tự bổ sung ngày.

Lịch sử: một output trước đây từng được hiệu chỉnh thủ công ở phần deadline KTH/Chalmers. Người dùng đã chạy lại baseline sau đó. Lượt sửa hiện tại không sửa output hay telemetry; chúng vẫn thuộc lần chạy trước khi cập nhật hồ sơ giả lập và luật mới.

**Thay đổi schema v2 (chỉ chỉnh file, chưa chạy hoặc kiểm thử bản sửa này):** deadline có cấu trúc và quote riêng; kết quả xét điều kiện có nhóm tiêu chí, lý do, mức hoàn thiện, checklist; baseline ghi telemetry thực tế. Các file trong `data/processed/` là kết quả của những lần chạy trước và chưa được tạo lại. Không suy ra số liệu chạy mới từ các ví dụ hoặc kết quả cũ.

`deadlines.value` nay là `list[Deadline] | null`. Mỗi phần tử có đủ `stage`, `date_text`, `time_text`, `timezone`, `note`, `evidence_quote`. Giữ `deadlines.evidence_quote` ở cấp cha để lưu dòng nguồn bao quát. Thiếu cả thông tin hạn thì cặp value/quote ở cấp cha vẫn là null. Ngày/giờ được giữ như nguồn, chưa tự chuyển ISO hoặc suy múi giờ. Ví dụ cấu trúc một mốc Oxford (mốc UCAS phải là phần tử riêng):

```json
{
  "stage": "Nộp đơn học bổng",
  "date_text": "26/01/2027",
  "time_text": "12:00",
  "timezone": "giờ Anh",
  "note": null,
  "evidence_quote": "Hạn: Đăng ký vào Oxford qua UCAS trước 15/10/2026; nộp đơn học bổng trước 12:00 giờ Anh ngày 26/01/2027."
}
```

KTH, SISGP và Oxford có hai mốc nên mẫu đã tách thành hai phần tử; loại mốc đầu của KTH vẫn cần xác minh. Chalmers có một mốc và một ghi chú trạng thái, không biến ghi chú thành deadline mới. Verification kiểm tra cả quote cấp cha lẫn từng quote con theo đường dẫn `deadlines.value[i]`. JSON Schema và file mẫu đã được sửa trực tiếp; không chạy script xuất schema. Schema mới không chấp nhận mảng chuỗi deadline của output cũ; cần tạo lại dữ liệu bằng phiên bản mới khi được phép chạy.

Mỗi kết quả Eligibility Engine bổ sung:

- `criteria_groups.passed`, `.failed`, `.insufficient_information`: danh sách tiêu chí với nhãn, lý do và `reason_types`.
- `evidence_completeness`: `complete`, `partial`, `insufficient`; không dùng điểm số để xếp hạng. `completeness` dạng điểm chỉ còn trong báo cáo v2 cũ.
- `verification_checklist`: các việc cần làm theo từng tiêu chí. Ví dụ kiểm tra trạng thái mở đơn của Chalmers; bổ sung thang GPA; xác minh ngưỡng IELTS; đối chiếu ngày nộp thực tế.
- `review_blockers`: các vấn đề ở cấp hồ sơ như quote chưa xác minh, nhầm học bổng hoặc bộ luật chưa đầy đủ. Bằng chứng không hợp lệ sẽ hạ các tiêu chí về unknown để không làm tăng điểm hoàn thiện sai.

Các mã lý do được giải thích ở `reason_type_labels`: `student_data_missing` (thiếu hồ sơ), `requirement_unspecified` (chưa có ngưỡng so sánh), `manual_assessment` (định tính), `program_scope_unverified`, `application_status_unverified`, `submission_history_missing`, `evidence_unverified`, `gpa_scale_missing`/`gpa_scale_mismatch`, `coverage_incomplete` và các mã đạt/chưa đạt. Một tiêu chí có thể có nhiều lý do cùng lúc, ví dụ chưa có ngưỡng IELTS và sinh viên chưa khai điểm.

Engine v3 không xuất `needs_review_ranking`. Kết quả được phân loại theo trạng thái và mức đầy đủ bằng chứng, giữ checklist theo từng luật nguyên tử.

Baseline mới ghi `metrics` trong kết quả và file riêng `baseline_results.run.json` (đổi bằng `--run-log`):

- `run_id`, giờ bắt đầu/kết thúc UTC và thời gian xử lý đo bằng đồng hồ monotonic; `stage_seconds` cho preflight, extraction, eligibility. Thời gian của kết quả thành công tính đến lúc hoàn thành xử lý, trước khi ghi file.
- `api_calls`: từng lần gọi SDK thực sự bắt đầu, gồm provider/model, endpoint, thời gian, HTTP status, trạng thái thành công/thất bại, `request_id` từ response header và `response_id` riêng từ response body. Không dùng response ID thay request ID.
- `tokens`: input/output/total, cached input/reasoning nếu nhà cung cấp báo; `token_totals` cộng số liệu được báo. Trường không có dữ liệu giữ null, không thay bằng 0 hoặc tự ước lượng.
- `llm_calls` được tính từ số bản ghi gọi SDK, không gán cố định. Retry vẫn tắt. Số lần gọi thể hiện các lần thử SDK, không chứng minh số lần nhà cung cấp xử lý/tính phí khi kết nối lỗi.

Nếu lỗi API hoặc validation sau khi bắt đầu pipeline, CLI cố ghi run log thất bại (kể cả metadata response đã nhận trước khi parse lỗi). Lỗi cấu hình CLI trước pipeline không tạo log. Log không lưu key, prompt hoặc nội dung trả lời. File kết quả và run log được thay thế riêng, không phải một giao dịch ghi hai file; dùng run_id/status để phân biệt kết quả cũ với lần chạy lỗi. Các lần chạy cũ không thể bổ sung token/thời gian/request ID thực bằng cách sửa lại JSON.

Luồng baseline đơn giản chạy từ **`baseline_pipeline.py`**:

```text
5 tài liệu TXT → Extraction (1 lần gọi LLM cho cả batch) → Eligibility Engine (Python) → JSON kết quả
```

Baseline hỗ trợ **Gemini, OpenAI, Groq và Mistral** qua `--provider`. Mặc định là Gemini với model `gemini-3.5-flash-lite`. File `.env` đã được tạo; điền `GEMINI_API_KEY` bằng API key thật từ [Google AI Studio](https://aistudio.google.com/apikey). `gen-lang-client-0417900055` được lưu ở `GOOGLE_CLOUD_PROJECT`: đây là project ID, không dùng thay API key. Project ID chỉ là thông tin cấu hình, không được gửi làm thông tin xác thực cho Gemini Developer API.

```env
LLM_PROVIDER=gemini
GEMINI_MODEL=gemini-3.5-flash-lite
GOOGLE_CLOUD_PROJECT=gen-lang-client-0417900055
GEMINI_API_KEY=YOUR_REAL_GEMINI_API_KEY
```

Chạy tại thư mục dự án:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe baseline_pipeline.py
```

Baseline tự đọc `.env` ở gốc dự án; biến môi trường đã tồn tại được ưu tiên, rồi mới đến giá trị từ file. Tham số `--provider` và `--model` ưu tiên cao nhất. `.env` được gitignore; `.env.example` là mẫu không chứa khóa bí mật.

Nếu baseline báo lỗi API, chương trình hiển thị provider, model, mã HTTP, các trường `status`/`code`/`message` được dịch vụ trả về và request ID nếu có. Không in toàn bộ response, header hay API key. `InternalServerError` chỉ cho biết lỗi thuộc nhóm HTTP 5xx; chưa đủ để kết luận do schema, quá tải hay model. Giữ lại dòng lỗi đã che key để chẩn đoán. Không tự đổi model hoặc retry: một lần chạy baseline vẫn chỉ thực hiện tối đa một request. Hướng dẫn lỗi dịch vụ xem [Gemini troubleshooting](https://aistudio.google.com/docs/troubleshooting).

| Provider | Biến API key | Biến model | API được dùng |
| --- | --- | --- | --- |
| `gemini` | `GEMINI_API_KEY` | `GEMINI_MODEL` | Gemini Chat Completions tương thích OpenAI |
| `openai` | `OPENAI_API_KEY` | `OPENAI_MODEL` | OpenAI Responses |
| `groq` | `GROQ_API_KEY` | `GROQ_MODEL` | Groq Chat Completions |
| `mistral` | `MISTRAL_API_KEY` | `MISTRAL_MODEL` | Mistral Chat Completions |

Gemini có model mặc định theo yêu cầu; các provider khác cần khai báo model hỗ trợ Structured Outputs bằng biến tương ứng hoặc `--model`. Chương trình dùng đúng key của provider được chọn, không tự lấy key OpenAI cho Gemini hay chuyển nhà cung cấp khi gặp lỗi. Ví dụ sau khi khai báo key/model tương ứng: `.\.venv\Scripts\python.exe baseline_pipeline.py --provider openai` (hoặc `groq`, `mistral`).

Adapter ở `src/scholarship_extractor/llm.py` dùng SDK OpenAI với endpoint riêng của mỗi provider và Pydantic để parse kết quả; tên SDK không có nghĩa là dữ liệu Gemini được gửi đến OpenAI. Model và tài khoản thực tế phải hỗ trợ Structured Outputs cùng schema hiện có. Đã kiểm thử HTTP giả lập cho cả 4 provider, chưa kiểm chứng bằng API thật do thiếu key. Khả năng tương thích tham khảo [Gemini](https://aistudio.google.com/docs/openai), [model Gemini 3.5 Flash-Lite](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite), [Groq](https://console.groq.com/docs/structured-outputs) và [Mistral](https://docs.mistral.ai/inference/conversations/structured-output/custom).

Cấu hình đa provider hiện áp dụng cho **baseline**. Các CLI Extraction/Recommendation chạy riêng ở phần dưới vẫn dùng cấu hình OpenAI riêng như trước.

File chính đọc `dataset/*.txt`, hồ sơ `dataset/student_profile/students_mock_data.json`, prompt trích xuất hiện có và `data/rules/scholarship_rules.json`. Nó gom các tài liệu vào **một request** dùng Structured Outputs, gắn kết quả với đúng `source_file`, rồi gọi hàm `evaluate_eligibility` cho mỗi cặp sinh viên–học bổng. Không chạy vòng lặp API theo từng file, không gọi Recommendation Agent hay LLM kiểm tra lại. Tắt SDK retry (`max_retries=0`): lỗi API hoặc đầu ra thiếu/trùng tài liệu sẽ dừng, không phát sinh lần gọi thứ hai trong lần chạy đó.

Kết quả nằm trong **`data/processed/baseline_results.json`**, gồm provider, model, metrics, đầu vào, dữ liệu trích xuất, thống kê, kết quả chi tiết và thứ hạng needs_review. Chỉ thay file kết quả sau khi toàn bộ pipeline xử lý thành công. Tùy chọn: `--source-dir`, `--students`, `--policies`, `--prompt`, `--provider`, `--model`, `--output`, `--run-log`. Thêm tài liệu cần thêm policy tương ứng trước khi chạy.

Baseline tái sử dụng nguyên Eligibility Engine hiện có, gồm phép kiểm tra quote bằng Python bên trong engine; đây không phải một agent hay lần gọi LLM bổ sung. Quote sai hoặc tên học bổng không khớp được trả `needs_review`. Bộ quy tắc đã cấu hình sẵn, không được LLM sinh trong pipeline. Đây là baseline một LLM với kiểm tra nguồn cục bộ, chưa phải thí nghiệm loại bỏ verification. Dữ liệu thiếu không được suy đoán. Engine v3 chỉ dùng `target_degree`, không thay thế bằng `degree` cũ; luật chưa xác minh trả unknown.

Chưa có kết quả API thật khi thiếu key. Kiểm thử baseline dùng phản hồi HTTP giả lập với 5 học bổng mẫu: đúng 1 request và 50 cặp đối chiếu; không phải kết quả được LLM mới sinh ra. Không tự dùng file mẫu khi API lỗi.

Recommendation Agent (LLM 2) nằm ở `agents/recommendation_agent.py`. Agent nhận hồ sơ sinh viên và kết quả Eligibility Engine, giải thích từng điều kiện rồi đưa gợi ý cá nhân hóa. System prompt ở `prompts/recommend_scholarships.md`; schema đầu ra ở `src/scholarship_extractor/recommendations.py`.

Cấu hình **hai model ID khác nhau**, cùng dùng OpenAI Responses API và hỗ trợ Structured Outputs. Model LLM 2 được chọn riêng bằng `RECOMMENDATION_MODEL`; không tự dùng lại `OPENAI_MODEL`. Thay các giá trị mẫu bằng model thực tế tài khoản có quyền dùng:

```powershell
$env:OPENAI_API_KEY = "YOUR_API_KEY"
$env:OPENAI_MODEL = "EXTRACTION_MODEL_ID"
$env:RECOMMENDATION_MODEL = "DIFFERENT_RECOMMENDATION_MODEL_ID"
.\.venv\Scripts\python.exe -m agents.recommendation_agent --eligibility data/processed/eligibility_results_sample.json
```

Lệnh trên dùng kết quả xét điều kiện mẫu đã có nhưng **gọi LLM API thật**, không phải chế độ mô phỏng. Mỗi sinh viên có một yêu cầu riêng (28 sinh viên → 28 yêu cầu logic, chưa tính retry). Chạy riêng một sinh viên bằng `--student-id S01`. Khi đã chạy pipeline thật, bỏ `--eligibility` để dùng mặc định `data/processed/eligibility_results.json`.

Có thể truyền `--model` và `--extraction-model` thay cho biến môi trường. Chương trình kiểm tra hai model ID khác nhau; model Extraction là thông tin do người chạy khai báo, chưa được truy xuất từ lịch sử API. Không bảo đảm hai ID/alias khác nhau luôn trỏ tới hai mô hình nền khác nhau; chọn đúng hai model riêng khi cấu hình.

Đầu ra mặc định: `data/processed/recommendations.json` và `data/processed/recommendations.md`. Markdown có tên sinh viên, tiêu đề từng học bổng, trạng thái do engine quyết định, giải thích và gợi ý. Có thể đổi bằng `--output` và `--markdown`. Chỉ ghi sau khi tất cả sinh viên được chọn xử lý thành công; mỗi file được thay thế riêng. Nếu lỗi giữa lúc ghi hai file, kiểm tra lại cả hai đầu ra.

LLM trả JSON bằng Structured Outputs; Python kiểm tra đúng sinh viên, đủ học bổng, không đổi trạng thái tổng thể hoặc trạng thái từng check, không bịa rule_id. Engine là nguồn quyết định; LLM không được tự nâng `needs_review` thành `eligible`. Hồ sơ khác với giá trị đã xét trong engine sẽ bị chặn và yêu cầu chạy lại engine. Phần giải thích và gợi ý là văn bản do LLM viết: các kiểm tra cấu trúc/tham chiếu **chưa chứng minh mọi câu diễn giải đúng ngữ nghĩa**; cần rà soát nội dung khi dùng thực tế.

Ngưỡng GPA/IELTS chưa công bố phải được giải thích là chưa xác định, không bịa số. Khi engine có điều kiện IELTS rõ ràng bị đánh `fail`, Python mới tính `score_gaps`, ví dụ 7.0 − 6.0 = 1.0. Không tính gap nếu điểm thiếu, ngưỡng thiếu hoặc kết quả tổng thể là `needs_review`. Dữ liệu hiện tại không có ngưỡng IELTS nên không sinh khoảng thiếu điểm. Quy tắc gọi API dựa trên [tài liệu Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs).

Recommendation Agent đã được kiểm thử bằng HTTP giả lập đi qua SDK thật với đủ 10 sinh viên/50 đề xuất; chưa có kết quả LLM thật khi thiếu API key. Nội dung kiểm thử không được coi là gợi ý do mô hình tạo ra.

Eligibility Engine nằm trong `agents/eligibility_engine.py`, đọc hồ sơ tại `dataset/student_profile/students_mock_data.json` và đối chiếu từng sinh viên với từng học bổng. Không gọi LLM. Bộ quy tắc tường minh nằm trong `data/rules/scholarship_rules.json`, mỗi quy tắc kèm trường dữ liệu và quote nguồn; không tự suy luận điều kiện từ văn bản tự do.

Chạy trên 28 hồ sơ và 11 bản ghi học bổng mẫu hiện có:

```powershell
.\.venv\Scripts\python.exe -m agents.eligibility_engine --scholarships examples/scholarships.json --output data/processed/eligibility_results_sample.json --as-of 2026-12-20
```

Khi đã chạy Extraction Agent thật, dùng `.\.venv\Scripts\python.exe -m agents.eligibility_engine`. Mặc định engine đọc `data/processed/scholarships.json` và ghi `data/processed/eligibility_results.json`. Có thể đổi `--students`, `--scholarships`, `--policies`, `--source-dir`, `--output`. Nếu chưa có kết quả trích xuất thật, lệnh mặc định báo thiếu file; không tự thay bằng dữ liệu mẫu.

Quy ước v3: dùng `target_degree` cho bậc học đích; không dùng `degree` hoặc `degree_is_target` cũ để thay thế. Không tự xác nhận ý nghĩa của hồ sơ cũ. `Đại học` và `Cử nhân` cùng ánh xạ thành bachelor. Không suy quốc tịch, giờ làm việc hoặc điều kiện đầu vào từ tên, highlights hay GPA gia hạn.

Kết quả mỗi cặp sinh viên–học bổng có một trong ba trạng thái:

- `ineligible`: cây điều kiện bắt buộc fail theo AND/OR và có bằng chứng đã xác minh; một nhánh OR fail riêng lẻ chưa đủ.
- `needs_review`: cây bắt buộc còn unknown, dữ liệu chưa xác minh hoặc coverage chưa đầy đủ. Thiếu thông tin không tự trở thành fail.
- `eligible`: toàn bộ quy tắc đều `pass` và bộ quy tắc được xác nhận đầy đủ (`coverage_complete: true`). Đây là kết quả sàng lọc theo quy tắc, không bảo đảm nhận học bổng.

Báo cáo giữ `student_id`, tên học bổng, lý do tổng thể và `checks` cho từng quy tắc: giá trị hồ sơ, giá trị yêu cầu, quote và trạng thái `pass`/`fail`/`unknown`. Tên học bổng phải khớp duy nhất với cấu hình nguồn; không ghép theo vị trí trong mảng. Verification được gọi lại với đúng file gốc trước khi kết luận.

Các bộ quy tắc hiện tại chỉ tự động quyết định phần **bậc học**. Quốc tịch, thư mời, phí học, ngành đủ điều kiện, kinh nghiệm, tuyển chọn định tính và thời điểm nộp vẫn cần kiểm tra thủ công. Cả 5 nguồn không công bố ngưỡng GPA/IELTS đầu vào nên engine giữ `unknown`, không tự tạo ngưỡng. Ngày hạn đã qua cũng không đủ chứng minh sinh viên chưa nộp hồ sơ. Vì vậy cả 5 bộ quy tắc có `coverage_complete: false`.

Engine có hỗ trợ quy tắc `minimum` để dùng sau khi có ngưỡng được nguồn nêu rõ. GPA phải có thang điểm khai báo ở cả hồ sơ và quy tắc, và hai thang phải trùng nhau; không tự quy đổi. Thiếu điểm/thang điểm trả `unknown`. Quy tắc được cấu hình và cần người phụ trách rà soát ý nghĩa; kiểm tra quote không chứng minh ngưỡng hay phép so sánh được diễn giải đúng.

Lần chạy bộ mẫu (21/12/2026, mốc 20/12/2026): **308 cặp = 3 eligible, 203 ineligible, 102 needs_review**. Cả 3 cặp eligible thuộc học bổng giả lập. Với 10 học bổng thật, không cặp nào eligible: nghĩa là chưa đủ căn cứ kết luận đủ điều kiện, không có nghĩa sinh viên không có cơ hội ứng tuyển. `tests/test_recommendation.py` dùng file này. Báo cáo nằm ở `data/processed/eligibility_results_sample.json`; đây là đối chiếu hồ sơ mock với học bổng mẫu, không phải kết quả trích xuất LLM mới.

File `agents/verification.py` kiểm tra từng `evidence_quote` bằng phép so khớp chuỗi con nguyên văn, có phân biệt chữ hoa/thường và khoảng trắng. Không gọi LLM hay cần API key. Extraction Agent cũng dùng hàm này để chặn quote không có thật.

Chạy verification riêng với bản ghi đầu tiên của bộ mẫu và đúng file nguồn tương ứng:

```powershell
.\.venv\Scripts\python.exe -m agents.verification --source dataset/scholarship_1_nus.txt --extraction examples/scholarships.json --record-index 0 --output data/processed/verification_nus.json
```

Đổi `--extraction` sang `data/processed/scholarships.json` để kiểm tra kết quả LLM thật. `--record-index` bắt đầu từ 0, bắt buộc khi JSON là mảng; bỏ tùy chọn này nếu JSON chỉ có một học bổng. Người gọi phải chọn đúng file gốc cho bản ghi; chương trình không đoán nguồn hoặc tìm quote trong toàn bộ dataset. Extraction Agent xuất bản ghi theo thứ tự tên file `.txt` đã sắp xếp.

Báo cáo riêng chứa `source_file`, `extraction_file`, `record_index`, `requires_review` và danh sách `fields`. Mỗi trường có `field`, `value`, `evidence_quote`, `verified`, `status`, `action`:

- Quote xuất hiện nguyên văn: `verified: true`, `status: "matched"`.
- Quote không xuất hiện: `verified: false`, `action: "reextract_or_manual_review"` — cần trích xuất lại hoặc kiểm tra thủ công. Chương trình chỉ đánh dấu, không tự gọi lại API.
- Cặp value/quote là null: `verified: null`, `status: "not_provided"`. Không có quote để kiểm tra; điều này không chứng minh tài liệu thật sự thiếu thông tin.

Mã thoát CLI: `0` nếu không có quote sai, `1` nếu cần xem lại, `2` nếu đầu vào/lệnh không hợp lệ. Báo cáo không thêm khóa vào schema trích xuất và không thay đổi dữ liệu đầu vào. Hàm dùng trực tiếp: `verify_scholarship(record, document)` trong `agents.verification`.

Extraction Agent chạy bằng `agents/extraction_agent.py`: đọc các file `.txt` trong `dataset/`, gửi từng file đến OpenAI Responses API với system prompt hiện có, nhận `Scholarship` qua Structured Outputs rồi lưu một mảng JSON vào `data/processed/scholarships.json`.

Chạy từ thư mục dự án bằng PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
$env:OPENAI_API_KEY = "YOUR_API_KEY"
$env:OPENAI_MODEL = "YOUR_STRUCTURED_OUTPUTS_MODEL_ID"
.\.venv\Scripts\python.exe -m agents.extraction_agent
```

Thay hai giá trị mẫu bằng API key và model ID hỗ trợ Responses API + Structured Outputs mà tài khoản có quyền dùng. Chương trình đọc biến môi trường trực tiếp, không tự tải `.env`. Không đưa API key vào mã nguồn. Mỗi file tạo một yêu cầu logic; SDK có thể thử lại tối đa 2 lần khi gặp lỗi tạm thời. Lần chạy thật gửi nội dung tài liệu đến OpenAI và sử dụng hạn mức API của tài khoản.

Tùy chọn: `--model`, `--input-dir`, `--output`, `--prompt`. Ví dụ: `.\.venv\Scripts\python.exe -m agents.extraction_agent --input-dir dataset --output data/processed/scholarships.json`. Thư mục mặc định được tính theo vị trí script; đầu ra được thay thế sau khi tất cả file thành công. Nếu một file lỗi, chương trình dừng với mã thoát khác 0 và giữ nguyên file kết quả cũ nếu có. Kiểm tra log thành công để tránh nhầm kết quả cũ với lần chạy mới.

Hàm `extract_scholarship(document, client=..., model=..., system_prompt=...)` nhận văn bản và trả đối tượng Pydantic `Scholarship`. Hàm `extract_directory(...)` đọc thư mục và lưu JSON. SDK dùng `client.responses.parse(..., text_format=Scholarship)` và `response.output_parsed`, không parse thủ công đầu ra LLM. Cách gọi theo [tài liệu Structured Outputs chính thức](https://developers.openai.com/api/docs/guides/structured-outputs).

Chạy kiểm thử không gọi API thật, không cần key:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Schema Pydantic v2 dựa trên 5 file học bổng trong `dataset/`, gồm **8 trường chính**:

| Trường | Kiểu | Nội dung |
| --- | --- | --- |
| `name` | `Evidence[str]` | Tên học bổng |
| `provider` | `Evidence[str]` | Đơn vị cấp |
| `country` | `Evidence[str]` | Quốc gia |
| `study_level` | `Evidence[str]` | Bậc học và phạm vi áp dụng |
| `benefits` | `Evidence[str]` | Quyền lợi và các khoản loại trừ |
| `eligibility` | `Eligibility` | Đối tượng, điều kiện, GPA, IELTS |
| `deadlines` | `Deadlines` (`Evidence[list[Deadline]]`) | Mỗi mốc có cấu trúc và quote riêng |
| `source_url` | `Evidence[HttpUrl]` | Nguồn truy xuất |

`Eligibility` có 4 trường con: `audience`, `requirements`, `gpa_requirement`, `ielts_requirement`, đều là `Evidence[str]`. Mỗi `Evidence[T]` chứa đúng `value: T | None` và `evidence_quote: str | None`. Tất cả khóa phải hiện diện. Nếu nguồn không nhắc đến trường đó, cả hai giá trị phải là `null`, kể cả `name`. Nếu nguồn nói “không công bố”, giữ lời ghi đó và quote nguyên văn. Chuỗi rỗng, danh sách hạn rỗng và khóa ngoài schema bị từ chối. Pydantic kiểm tra hai giá trị cùng null hoặc cùng có dữ liệu; ràng buộc này không tự xuất thành JSON Schema.

Ví dụ thiếu thông tin: `{"value": null, "evidence_quote": null}`. Ví dụ có thông tin: `{"value": "Singapore", "evidence_quote": "Quốc gia: Singapore"}`. Quote không bị tự động trim hoặc chuẩn hóa.

Giữ GPA/IELTS dạng văn bản vì cả 5 tài liệu đều không nêu ngưỡng đầu vào cụ thể. GPA 3,50 của NUS là điều kiện **gia hạn**. Hạn là danh sách đối tượng có ngày/giờ/múi giờ/ghi chú và quote riêng. Schema này ưu tiên trích xuất đầy đủ; chưa chuẩn hóa ngày để tính hạn tự động.

```text
dataset/                         # 11 tài liệu nguồn, gồm 1 giả lập
baseline_pipeline.py             # Luồng baseline: 1 request LLM → engine → kết quả
agents/extraction_agent.py       # CLI và hàm gọi LLM API
agents/verification.py           # Kiểm tra quote nguyên văn
agents/eligibility_engine.py     # Đối chiếu hồ sơ với quy tắc
agents/recommendation_agent.py   # LLM 2 giải thích và gợi ý
data/rules/scholarship_rules.json # Quy tắc có bằng chứng theo từng học bổng
src/scholarship_extractor/
    __init__.py
    schemas.py                   # Nguồn định nghĩa schema
    recommendations.py          # Schema đầu vào/đầu ra Recommendation Agent
schemas/scholarship.schema.json   # JSON Schema xuất từ Pydantic
prompts/extract_scholarship.md     # Prompt cho bước trích xuất bằng AI
prompts/recommend_scholarships.md # Prompt LLM 2
examples/scholarships.json        # 11 bản ghi mẫu từ dataset
scripts/export_schema.py          # Xuất lại JSON Schema
data/processed/                  # JSON của lần trích xuất thành công
tests/test_extraction_agent.py   # Kiểm thử SDK bằng HTTP giả lập
pyproject.toml
```

Cài đặt và xuất schema:

```powershell
python -m pip install -e .
python scripts/export_schema.py
```

Agent truyền model `Scholarship` qua Structured Outputs và từ chối phản hồi bị từ chối, chưa hoàn tất, thiếu kết quả đã parse hoặc quote không xuất hiện trong nguồn. URL vẫn được Pydantic kiểm tra bằng `HttpUrl`; JSON Schema dùng chuỗi với pattern HTTP(S) thay cho `format: uri` vì API không hỗ trợ định dạng URI đó. Đoạn dưới chỉ dùng để kiểm tra JSON đã lưu cục bộ:

```python
from scholarship_extractor import Scholarship

record = Scholarship.model_validate_json(ai_response)
print(record.model_dump_json(indent=2))
```

Kiểm tra cả bộ mẫu:

```python
from pathlib import Path
from pydantic import TypeAdapter
from scholarship_extractor import Scholarship

records = TypeAdapter(list[Scholarship]).validate_json(
    Path("examples/scholarships.json").read_text(encoding="utf-8")
)
assert len(records) == 5
```

Kiểm tra `evidence_quote in document` chỉ phát hiện **trích dẫn không có thật** (không xuất hiện nguyên văn trong tài liệu). Nó không chứng minh `value` hiểu đúng quote: quote ghi “GPA 3.2” nhưng value ghi “2.3” vẫn vượt qua phép kiểm tra này. Structured Outputs kiểm soát cấu trúc, không bảo đảm tính đúng đắn ngữ nghĩa. Pydantic cũng không tự kiểm tra quote với tài liệu nguồn.

Hướng mở rộng cho khóa luận: thêm một bước hoặc agent thứ hai đối chiếu quote với value, kiểm tra số liệu, đơn vị, phủ định và điều kiện áp dụng. Bước này chưa được triển khai và cũng cần đánh giá độ chính xác riêng.

Dữ liệu trong `examples/` là mẫu cục bộ, không phải kết quả chạy LLM thật; chưa xác minh thông báo học bổng trên web. Các mẫu dùng nguyên dòng có nhãn làm quote theo định dạng của dataset. Kiểm thử dùng HTTP giả lập nhưng đi qua bộ parse Pydantic thật của SDK; không chứng minh model hoặc tài khoản thực tế chấp nhận yêu cầu. Muốn có kết quả LLM thật, cấu hình key/model và chạy lệnh trên.
