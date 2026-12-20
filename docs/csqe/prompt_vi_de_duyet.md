# Prompt CSQE / KEQE – bản dịch tiếng Việt để duyệt

Nguồn: mã nguồn chính thức của CSQE (Lei et al., EACL 2024), file `csqe.py` trong repo `github.com/Yibin-Lei/CSQE`.
Nguyên tắc dịch: **sát nghĩa, giữ nguyên cấu trúc**, chỉ đổi ngôn ngữ và ví dụ mẫu. Không thêm hướng dẫn mới (vì cô dặn chạy phương pháp có sẵn, không tự chế thêm).

Cách duyệt: với mỗi khối, nếu đồng ý thì để nguyên; nếu muốn sửa thì ghi bản sửa vào dòng `Góp ý:` ngay bên dưới, kèm lý do ngắn.
`{q}` là chỗ điền câu hỏi, `{tài liệu}` là chỗ điền danh sách tài liệu – **giữ nguyên các chỗ này**.

---

## 1. KEQE – LLM tự viết đoạn trả lời giả định

### 1a. System prompt

| Gốc (tiếng Anh) | Bản dịch |
|---|---|
| You are a helpful assistant. | Bạn là một trợ lý hữu ích. |

Góp ý:

### 1b. User prompt

Gốc:
```
Please write a passage to answer the question
Question: {q}
Passage:
```

Bản dịch:
```
Hãy viết một đoạn văn để trả lời câu hỏi
Câu hỏi: {q}
Đoạn văn:
```

Góp ý:

---

## 2. CSQE – LLM đọc tài liệu truy xuất được và trích câu then chốt

### 2a. System prompt

Gốc:
> You are an efficient search assistant. I will provide you with a query and its initially retrieved documents. You will begin by examining the initially retrieved documents and identifying the ones that are relevant, even partially, to the query. Once the relevant documents are identified, you will extract the key sentences from each document that contribute to their relevance.

Bản dịch:
> Bạn là một trợ lý tìm kiếm hiệu quả. Tôi sẽ cung cấp cho bạn một truy vấn và các tài liệu được truy xuất ban đầu cho truy vấn đó. Bạn sẽ bắt đầu bằng việc xem xét các tài liệu được truy xuất ban đầu và xác định những tài liệu có liên quan, dù chỉ một phần, đến truy vấn. Sau khi xác định được các tài liệu liên quan, bạn sẽ trích ra những câu then chốt trong từng tài liệu góp phần làm nên sự liên quan đó.

Góp ý:

### 2b. User prompt (dùng cho cả ví dụ mẫu lẫn câu hỏi thật)

Gốc:
```
Query: "{q}"
Retrieved documents:
1. {d1}
2. {d2}
...

You will begin by examining the initially retrieved documents and identifying the ones that are relevant, even partially, to the query. Once the relevant documents are identified, you will extract the key sentences from each document that contribute to their relevance.
```

Bản dịch:
```
Truy vấn: "{q}"
Các tài liệu được truy xuất:
1. {d1}
2. {d2}
...

Bạn sẽ bắt đầu bằng việc xem xét các tài liệu được truy xuất ban đầu và xác định những tài liệu có liên quan, dù chỉ một phần, đến truy vấn. Sau khi xác định được các tài liệu liên quan, bạn sẽ trích ra những câu then chốt trong từng tài liệu góp phần làm nên sự liên quan đó.
```

Góp ý:

### 2c. Mẫu câu trả lời (assistant) trong ví dụ

Gốc:
```
Based on the query "{q}", I have examined the initially retrieved documents. Here are the relevant documents and the key sentences extracted from each:
Document 1:
"<câu then chốt>"
"<câu then chốt>"

Document 3:
"<câu then chốt>"
```

Bản dịch:
```
Dựa trên truy vấn "{q}", tôi đã xem xét các tài liệu được truy xuất ban đầu. Dưới đây là các tài liệu liên quan và những câu then chốt được trích từ mỗi tài liệu:
Tài liệu 1:
"<câu then chốt>"
"<câu then chốt>"

Tài liệu 3:
"<câu then chốt>"
```

Góp ý:

---

## 3. Câu hỏi cần quyết

**3.1. Dùng "truy vấn" hay "câu hỏi"?** Bản gốc dùng *query*. Bản dịch đang dùng "truy vấn" cho sát nghĩa; nhưng dữ liệu là câu hỏi của người dùng, nên "câu hỏi" có thể tự nhiên hơn với LLM.
Chọn: ☐ giữ "truy vấn"  ☐ đổi thành "câu hỏi"

**3.2. Ghi chú khác (nếu có):**
