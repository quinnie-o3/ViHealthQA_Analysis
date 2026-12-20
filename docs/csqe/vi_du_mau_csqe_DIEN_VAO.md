# Ví dụ mẫu CSQE tiếng Việt – MẪU ĐỂ ĐIỀN

Người soạn:
Ngày:

## 1. Câu hỏi được chọn

Ứng viên số (1–5):
query_id:
Lý do chọn (1–2 câu):

## 2. Các tài liệu đưa vào ví dụ

Chọn **4 tài liệu** trong 10 tài liệu của ứng viên (giống ví dụ gốc của bài báo có 4 tài liệu), giữ **thứ tự hạng BM25**. Bắt buộc:
- có câu trả lời đúng (★);
- có ít nhất 1 tài liệu **không liên quan**;
- nên có 1 tài liệu **liên quan một phần** (nếu có).

| Số thứ tự trong ví dụ | Hạng BM25 | doc_id | Đánh giá: liên quan / liên quan một phần / không liên quan |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |

## 3. Câu trả lời mẫu

Quy tắc (bắt buộc, vì máy sẽ tự đọc phần này):
1. Mở đầu bằng câu: `Dựa trên truy vấn "<câu hỏi>", tôi đã xem xét các tài liệu được truy xuất ban đầu. Dưới đây là các tài liệu liên quan và những câu then chốt được trích từ mỗi tài liệu:` (nếu nhóm chọn đổi "truy vấn" thành "câu hỏi" ở file prompt thì đổi ở đây cho khớp).
2. Mỗi tài liệu liên quan (kể cả liên quan một phần) một mục `Tài liệu N:`, với **N là số thứ tự trong ví dụ (1–4)**, không phải hạng BM25. Bỏ qua tài liệu không liên quan.
3. Mỗi câu then chốt nằm trên **một dòng riêng**, trong **dấu ngoặc kép thẳng** `"..."`.
4. Câu then chốt phải **chép nguyên văn** từ tài liệu (copy–paste, không sửa chữ, không tóm tắt). Chỉ chọn câu thực sự giúp trả lời câu hỏi; thường 1–3 câu mỗi tài liệu.
5. Không dùng dấu `"` bên trong câu then chốt (nếu tài liệu có, bỏ dấu đó đi).

Viết vào khung dưới đây:

```
Dựa trên truy vấn "...", tôi đã xem xét các tài liệu được truy xuất ban đầu. Dưới đây là các tài liệu liên quan và những câu then chốt được trích từ mỗi tài liệu:
Tài liệu _:
"..."

Tài liệu _:
"..."
```

## 4. Ghi chú (tuỳ chọn)

Điều gì khó quyết định khi soạn, hoặc nhận xét về chất lượng tài liệu BM25 trả về:
