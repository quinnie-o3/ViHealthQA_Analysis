# Handoff – CSQE: soạn ví dụ mẫu tiếng Việt và duyệt prompt

**Deadline: 23:00 tối nay, Chủ nhật 20/12/2026**
Thời gian ước tính: 2–2,5 giờ. Không cần máy mạnh, không cần chạy code, không cần Colab.

## Bối cảnh (đọc 2 phút)

Theo góp ý của cô Chi, sau BM25, Dense và Hybrid (đã chạy xong trên tập dev), nhóm chạy thêm **một phương pháp mở rộng truy vấn có sẵn: CSQE** (Lei et al., EACL 2024), rồi phân tích khi nào mở rộng truy vấn giúp ích hay gây hại.

CSQE hoạt động như sau: BM25 tìm 10 tài liệu đầu cho câu hỏi; LLM (Qwen2.5-7B-Instruct) đọc 10 tài liệu đó, chọn tài liệu liên quan và **trích nguyên văn các câu then chốt**; các câu này được ghép vào câu hỏi để tìm lại lần hai. LLM học cách làm từ **đúng 1 ví dụ mẫu** đặt trong prompt.

Bài báo gốc dùng ví dụ và prompt tiếng Anh. Nhóm đã quyết định dùng **ví dụ tiếng Việt lấy từ chính ViHealthQA**. Code đang được viết song song; **phần của bạn là đầu vào bắt buộc** – chưa có thì chưa chạy được.

## Input (nhận kèm văn bản này, trong thư mục `docs/csqe/` của repo)

| File | Nội dung |
|---|---|
| `ung_vien_vi_du_mau.md` | 5 câu hỏi ứng viên từ **tập train**, mỗi câu kèm 10 tài liệu BM25 trả về (đã cắt còn 128 từ), đánh dấu ★ câu trả lời đúng |
| `prompt_vi_de_duyet.md` | Prompt KEQE và CSQE: bản gốc tiếng Anh và bản dịch tiếng Việt |
| `vi_du_mau_csqe_DIEN_VAO.md` | Mẫu để điền ví dụ mẫu |

## Tiến hành

### Việc 1 – Duyệt prompt tiếng Việt (~30 phút)

Mở `prompt_vi_de_duyet.md`:
1. Đọc từng khối (1a, 1b, 2a, 2b, 2c), so với bản gốc tiếng Anh.
2. Đồng ý thì để trống dòng `Góp ý:`; muốn sửa thì ghi bản sửa và lý do ngắn.
3. Trả lời câu 3.1: dùng "truy vấn" hay "câu hỏi".

Tiêu chí: sát nghĩa bản gốc, tự nhiên với người Việt, **không thêm hướng dẫn mới** (ví dụ không thêm "hãy trả lời ngắn gọn", "hãy là bác sĩ"...) – vì cô yêu cầu chạy phương pháp có sẵn.

### Việc 2 – Soạn ví dụ mẫu (~1,5–2 giờ)

1. Đọc cả 5 ứng viên trong `ung_vien_vi_du_mau.md`.
2. Chọn **1 ứng viên** tốt nhất để làm mẫu: câu hỏi rõ ràng, có câu trả lời đúng (★) dễ nhận ra, và trong 10 tài liệu có cả tài liệu liên quan một phần lẫn không liên quan.
3. Trong 10 tài liệu của ứng viên đó, chọn **4 tài liệu**, giữ thứ tự hạng BM25: bắt buộc có tài liệu ★ và ít nhất 1 tài liệu không liên quan; nên có 1 tài liệu liên quan một phần.
4. Điền `vi_du_mau_csqe_DIEN_VAO.md` theo đúng quy tắc trong file, đặc biệt:
   - câu then chốt **chép nguyên văn** (copy–paste) từ tài liệu;
   - mỗi câu một dòng, trong **ngoặc kép thẳng** `"..."`;
   - đánh số tài liệu theo thứ tự trong ví dụ (1–4), không theo hạng BM25.

## Không được làm

- Không lấy câu hỏi hay tài liệu ngoài 5 ứng viên (các ứng viên đã được lọc để không trùng với tập dev/test và không chứa thông tin cá nhân).
- Không sửa chữ trong câu then chốt, không tóm tắt hay viết lại.
- Không thêm hướng dẫn mới vào prompt.

## Output (gửi lại trước 23:00 tối nay)

1. `vi_du_mau_csqe_DIEN_VAO.md` – đã điền đủ 4 mục.
2. `prompt_vi_de_duyet.md` – đã điền góp ý (hoặc để trống nếu đồng ý tất cả) và trả lời câu 3.1.

Gửi qua: push vào thư mục `docs/csqe/` của repo, hoặc gửi file trực tiếp.

## Sau khi bạn gửi

Nhóm duyệt ví dụ và prompt → đưa vào code → chạy thử 20 câu (smoke) → chạy 300 câu dev với seed 1. Phần chạy dev và seed 3 trên Colab sẽ do bạn đảm nhận ở bước sau (có hướng dẫn riêng).

Có gì chưa rõ thì nhắn ngay, đừng đoán.
