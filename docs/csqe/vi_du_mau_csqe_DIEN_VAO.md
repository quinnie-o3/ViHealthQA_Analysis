# Ví dụ mẫu CSQE tiếng Việt – MẪU ĐỂ ĐIỀN

Người soạn: Nguyễn Trương Yến Nhi
Ngày: 20/12/2026

## 1. Câu hỏi được chọn

Ứng viên số (1–5): 1
query_id: q_06429
Lý do chọn (1–2 câu): Câu hỏi ngắn, rõ, một ý; câu trả lời đúng (★, hạng 3) dễ nhận ra và 4 tài liệu đầu có đủ ba mức liên quan / liên quan một phần / không liên quan, giống cấu trúc ví dụ gốc của bài báo. Không chọn ứng viên 3 (vaccine Covid) vì chủ đề này chiếm tỷ lệ lớn trong dev/test và có tài liệu gần trùng với câu trả lời đúng.

## 2. Các tài liệu đưa vào ví dụ

Chọn **4 tài liệu** trong 10 tài liệu của ứng viên (giống ví dụ gốc của bài báo có 4 tài liệu), giữ **thứ tự hạng BM25**. Bắt buộc:
- có câu trả lời đúng (★);
- có ít nhất 1 tài liệu **không liên quan**;
- nên có 1 tài liệu **liên quan một phần** (nếu có).

| Số thứ tự trong ví dụ | Hạng BM25 | doc_id | Đánh giá: liên quan / liên quan một phần / không liên quan |
|---|---|---|---|
| 1 | 1 | doc_02685 | liên quan |
| 2 | 2 | doc_06926 | liên quan một phần |
| 3 | 3 | doc_06370 | liên quan (★ câu trả lời đúng) |
| 4 | 4 | doc_09123 | không liên quan |

## 3. Câu trả lời mẫu

Quy tắc (bắt buộc, vì máy sẽ tự đọc phần này):
1. Mở đầu bằng câu: `Dựa trên truy vấn "<câu hỏi>", tôi đã xem xét các tài liệu được truy xuất ban đầu. Dưới đây là các tài liệu liên quan và những câu then chốt được trích từ mỗi tài liệu:` (nếu nhóm chọn đổi "truy vấn" thành "câu hỏi" ở file prompt thì đổi ở đây cho khớp).
2. Mỗi tài liệu liên quan (kể cả liên quan một phần) một mục `Tài liệu N:`, với **N là số thứ tự trong ví dụ (1–4)**, không phải hạng BM25. Bỏ qua tài liệu không liên quan.
3. Mỗi câu then chốt nằm trên **một dòng riêng**, trong **dấu ngoặc kép thẳng** `"..."`.
4. Câu then chốt phải **chép nguyên văn** từ tài liệu (copy–paste, không sửa chữ, không tóm tắt). Chỉ chọn câu thực sự giúp trả lời câu hỏi; thường 1–3 câu mỗi tài liệu.
5. Không dùng dấu `"` bên trong câu then chốt (nếu tài liệu có, bỏ dấu đó đi).

Viết vào khung dưới đây:

```
Dựa trên truy vấn "Trẻ sơ sinh đi tiểu ra màu hồng là dấu hiệu bệnh gì?", tôi đã xem xét các tài liệu được truy xuất ban đầu. Dưới đây là các tài liệu liên quan và những câu then chốt được trích từ mỗi tài liệu:
Tài liệu 1:
"Nếu trẻ đi tiểu ra máu hồng đỏ có dây dính, en nên khám bác sĩ sớm."
"Nếu bé tiểu ra dịch màu cà rốt nhạt, cảm thấy có lợn cợn bột nhỏ, toàn trạng bé hoàn toàn bình thường thì mẹ đừng lo."

Tài liệu 2:
"Nước tiểu màu hồng, màu đỏ hoặc màu cola - đây là dấu hiệu có máu trong nước tiểu"

Tài liệu 3:
"Việc bé tiểu ra có màu hồng bố mẹ nên xem nó hồng hay màu cam, sờ vào có độ nhám dưới tay hay chỉ là các sợi tơ huyết bám dính."
"Thông thường các em bé có thể tiểu ra tinh thể urat trong nước tiểu, tinh thể này kết hợp với không khí sẽ có màu carot và có bột nhám dưới tay khi chạm vào."
"Nếu đúng vậy bạn có thể yên tâm để nhà theo dõi."
```

## 4. Ghi chú (tuỳ chọn)

Điều gì khó quyết định khi soạn, hoặc nhận xét về chất lượng tài liệu BM25 trả về:
- Tài liệu 2 (doc_06926) bị dính liền các câu, không có dấu chấm ngăn cách ("...trong nước tiểuNước tiểu có mùi nặng..."), nên câu then chốt là đoạn chép nguyên văn từ "Nước tiểu màu hồng" đến "trong nước tiểu", không có dấu chấm cuối. Tài liệu này nói về viêm đường tiết niệu ở người lớn nên chỉ liên quan một phần (giải thích nước tiểu màu hồng là dấu hiệu có máu).
- Tài liệu 1 có lỗi chính tả "en nên" trong bản gốc, giữ nguyên vì quy tắc chép nguyên văn.
- Đã kiểm tra bằng máy: cả 6 câu then chốt đều là chuỗi con nguyên văn của tài liệu tương ứng trong `ung_vien_vi_du_mau.json`, không có dấu `"` bên trong.
