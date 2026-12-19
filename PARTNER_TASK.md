# Nhiệm vụ cho partner – RQ1: chạy Hybrid (RRF) trên ViHealthQA

## 1. Mục tiêu

Nhóm đang trả lời câu hỏi nghiên cứu **RQ1: các phương pháp truy xuất hiện có hoạt động tốt đến đâu trên ViHealthQA?**
Dữ liệu, bộ đánh giá, BM25 và Dense đã được chuẩn bị và chạy kiểm chứng. Nhờ bạn **chạy** (không cần viết code) baseline còn lại – **Hybrid** – trên Google Colab, kèm bảng so sánh 3 phương pháp:

| Baseline | Mô tả |
|---|---|
| **Dense** | `intfloat/multilingual-e5-large` (pretrained, không fine-tune), đầu vào `query:` / `passage:`, tối đa 512 token, embedding chuẩn hóa, tìm kiếm chính xác (FAISS `IndexFlatIP`), fp32 trên GPU T4 |
| **Hybrid** | Reciprocal Rank Fusion của BM25 và Dense: `RRF(d) = 1/(60 + rank_BM25(d)) + 1/(60 + rank_Dense(d))`, top-1000 mỗi phương pháp |

Hybrid ghép kết quả xếp hạng của BM25 và Dense, nên notebook **chạy lại cả BM25 và Dense** trên máy của bạn trước khi chạy Hybrid. Lý do: (1) Hybrid cần file kết quả của hai phương pháp này nằm trên cùng runtime; (2) thời gian truy xuất của 3 phương pháp được đo trên cùng phần cứng; (3) kiểm tra chéo – chỉ số BM25 và Dense của bạn phải **trùng khớp** với kết quả tham chiếu (mục 5).

Phạm vi lần này: **chỉ tập dev** (20 query chạy thử + 300 query dev cố định). **Không chạy trên tập test.**

## 2. Bạn nhận được

- `ViHealthQA_code.zip` – toàn bộ code (không chứa dữ liệu; notebook tự tải dữ liệu gốc từ Hugging Face ở phiên bản cố định).
- `rq1_baselines.ipynb` – notebook Colab chạy mọi bước.
- File này (`PARTNER_TASK.md`, cũng có trong zip).

Cần có: tài khoản Google dùng được Colab GPU (bản miễn phí T4 là đủ). Thời gian ước tính: 15–25 phút trên T4 (lần chạy tham chiếu: tải mô hình E5 ~2,2 GB khoảng 1 phút, mã hóa 9.893 document khoảng 5 phút).

## 3. Các bước

1. Mở <https://colab.research.google.com> → **File → Upload notebook** → chọn `rq1_baselines.ipynb`.
2. **Runtime → Change runtime type → T4 GPU → Save**.
3. Mở bảng **Files** (biểu tượng thư mục bên trái), **kéo thả `ViHealthQA_code.zip`** vào (thư mục `/content`). Chờ tải xong.
4. **Runtime → Run all**. Không đóng tab trong lúc chạy.
5. Khi ô 9 chạy xong, trình duyệt tự tải về **`rq1_outputs.zip`**. Nếu không tự tải: bảng Files → chuột phải `rq1_outputs.zip` → Download.
6. **File → Download → Download .ipynb** để lưu notebook kèm toàn bộ output.

## 4. Không được làm

- Không sửa code, `configs/rq1.yaml` hay các ô notebook (trừ trường hợp hết bộ nhớ ở mục 7).
- Không chạy phần **Stage 3 / test** (ô cuối, đang bị khóa) và không dùng `--final`.
- Không fine-tune, không đổi mô hình, không đổi độ dài tối đa, không đổi tham số RRF.
- Không chỉnh hay chọn lọc kết quả; gửi nguyên trạng, kể cả khi có lỗi.

## 5. Tự kiểm tra trước khi gửi

| Ô | Phải thấy |
|---|---|
| 1 | `Tesla T4` (hoặc GPU khác – ghi rõ khi gửi) |
| 2 | `code bundle sha256:` **đúng giá trị người gửi cung cấp**; dòng commit `d90a62deedfc822a15de3f35535bb41474e4d3f4` |
| 3 | `22/22 checks passed` và `corpus_version: bc95835a351b` |
| 4 | Tất cả test `passed` (1 test `skipped` là bình thường) |
| 5 | BM25 trên `dev_subset`: `status={'ok': 300}`, **`ndcg@10 0.4010`**, **`mrr@10 0.3634`**, **`recall@100 0.6833`** (phải trùng khớp; thời gian có thể khác) |
| 6 | Dense trên `dev_subset`: `status={'ok': 300}`, **`ndcg@10 0.5159`**, **`mrr@10 0.4775`**, **`recall@100 0.8600`**; `revision 3d7cfbdacd47fdda877c5cd8a79fbcc4f2a574f3`; `docs_truncated: 154`. Trên T4 phải trùng khớp; trên GPU khác có thể lệch ở chữ số thứ 4 – ghi rõ khi gửi |
| 7 | Hybrid: `status={'ok': 300}` |
| 8 | Bảng so sánh 3 phương pháp |

Nếu một dòng không khớp: **dừng lại**, chụp màn hình và báo lại, không tự sửa.

## 6. Gửi lại

1. **`rq1_outputs.zip`** (bắt buộc) – chứa:
   - `outputs/rq1/{smoke,dev}/<method>_results.jsonl` – kết quả xếp hạng từng query;
   - `<method>_run_meta.json` – cấu hình, phiên bản thư viện, revision mô hình, phần cứng, thời gian mã hóa/dựng chỉ mục;
   - `<method>_eval_*/` – chỉ số từng query và tổng hợp (kèm khoảng tin cậy 95%);
   - `dev/baseline_metrics.csv`, `dev/significance_tests.csv`, `dev/comparison.md`;
   - `manifest.json`, `environment_pip_freeze.txt`, `nvidia_smi.txt`.
2. **Notebook đã chạy** (`.ipynb` tải ở bước 3.6) – để kiểm tra log.
3. **Vài dòng ghi chú**: GPU thực tế, tổng thời gian, có dùng `--batch-size 16` hay không, lỗi hoặc cảnh báo bất thường.

## 7. Sự cố thường gặp

- **`CUDA out of memory`** ở ô 6: sửa hai lệnh trong ô 6 thành `... --batch-size 16`, chạy lại từ ô 6, và ghi chú lại.
- **Runtime bị ngắt / hết thời gian**: kéo thả lại `ViHealthQA_code.zip` nếu nó đã mất, rồi **Run all** lại; kết quả có tính tất định nên không ảnh hưởng.
- **Tải mô hình chậm hoặc lỗi mạng**: chạy lại ô 6.
- **`Run all` bị khóa** (thông báo notebook đang được chia sẻ cho nhiều người sửa): chạy lần lượt từng ô bằng **Shift+Enter**, từ ô 1 đến ô 9. Tránh bằng cách dùng bản notebook do chính bạn upload (bước 3.1), không mở notebook trên Drive của người khác.
- **`revision` của Dense khác giá trị ở mục 5** (mô hình trên Hugging Face đã được cập nhật): vẫn chạy hết, nhưng ghi rõ trong ghi chú.
- **Assertion ở ô 3** (`corpus_version` khác): dừng và báo lại – dữ liệu không khớp phiên bản tham chiếu.
