# ViHealthQA – Deduplication report

- Generated: 2026-12-18T14:01:25+00:00
- Input: `data\interim\samples_clean.jsonl` (sha256 `5c94c8e251aded28…`)
- Duplicates = exact match of the cleaned text (see cleaning_report.md).

## Samples

| Split | Rows |
|---|---|
| train | 7009 |
| dev | 993 |
| test | 2013 |
| total | 10015 |

Empty after cleaning – questions: 0, answers: 0.

## Exact duplicates (all splits pooled)

| Item | Rows | Unique | Redundant rows | Groups with >1 row | Rows in those groups | Max group size |
|---|---|---|---|---|---|---|
| answers | 10015 | 9893 | 122 | 90 | 212 | 7 |
| questions | 10015 | 9990 | 25 | 25 | 50 | 2 |
| pairs | 10015 | 10001 | 14 | 14 | 28 | 2 |

**Corpus size after merging identical answers: 9893 documents.**

## Redundant rows within each split

| Split | Questions | Answers | (Q, A) pairs |
|---|---|---|---|
| train | 9 | 70 | 5 |
| dev | 1 | 2 | 1 |
| test | 1 | 5 | 1 |

## Unique items shared across splits

| Splits | Questions | Answers | (Q, A) pairs |
|---|---|---|---|
| train-dev | 4 | 16 | 4 |
| train-test | 9 | 25 | 2 |
| dev-test | 1 | 6 | 1 |

## Dev/test queries that overlap with train

| Split | Queries | Question seen in train | Answer seen in train | Pair seen in train |
|---|---|---|---|---|
| dev | 993 | 4 | 16 | 4 |
| test | 2013 | 9 | 25 | 2 |

These queries are kept and flagged (`*_in_other_splits`) so results can also be reported on a de-duplicated subset.

## Identical questions with different answers

11 questions (22 rows). Each row stays a separate query with only its own answer as relevant; this is a known source of incomplete relevance labels.

| Question group | Question (truncated) | Query IDs | Doc IDs |
|---|---|---|---|
| qg_00003 | Đặt lưu lượng khí hệ thống Jackson-Rees thấp hơn quy định khi sử dụng gây mê cho | q_00003, q_04347 | doc_00003, doc_04316 |
| qg_00762 | Kết quả xét nghiệm máu cho biết điều gì? | q_00763, q_06381 | doc_00762, doc_06325 |
| qg_01299 | Phụ nữ đang nuôi con bằng sữa mẹ có được tiêm vaccine Covid-19 như AstraZeneca k | q_01301, q_01926 | doc_01297, doc_01917 |
| qg_03769 | Điều trị dứt điểm rối loạn giấc ngủ như thế nào? | q_03774, q_09018 | doc_03747, doc_08911 |
| qg_04637 | Vaccine Covid-19 có triển khai tiêm dịch vụ không? Mình muốn đăng ký thì phải là | q_04643, q_09467 | doc_04605, doc_02293 |
| qg_05029 | Nữ giới rối loạn tiền đình điều trị như thế nào? | q_05035, q_08185 | doc_04995, doc_08092 |
| qg_05460 | Em muốn tiêm mũi vaccine Covid-19 Pfizer hay mũi tiêm Moderna thì đăng ký tiêm ở | q_05467, q_05593 | doc_01500, doc_05547 |
| qg_05483 | gia đình tôi muốn đăng ký tiêm vaccine Covid-19 thì làm sao? | q_05490, q_09004 | doc_05444, doc_02832 |
| qg_05720 | Điều trị suy nhược thần kinh như thế nào? | q_05728, q_08890 | doc_05680, doc_08786 |
| qg_05839 | Xét nghiệm Pepsinogen như thế nào là nguy hiểm? | q_05847, q_09768 | doc_05797, doc_09648 |
| qg_06955 | Tôi và gia đình muốn tiêm mũi vaccine Covid-19 Pfizer hoặc mũi tiêm Moderna thì  | q_06964, q_08250 | doc_06896, doc_01500 |

## Most frequent duplicated answers

| Doc ID | Occurrences | Splits | Preview |
|---|---|---|---|
| doc_01500 | 7 | train, test | Hiện nay vaccine phòng Covid-19 của Pfizer và Modena của Mỹ chưa được nhập về Việt Nam và cũng chưa có cơ chế tiêm dịch vụ đối với những vắc xin này. … |
| doc_00702 | 6 | train | Nếu các bệnh lý mãn tính đã ổn định trong vòng 3 tháng trước khi tiêm chủng (có nghĩa là bệnh không cần thay đổi điều trị đáng kể hoặc nhập viện vì bệ… |
| doc_01265 | 5 | train, dev, test | Nếu các bệnh lý mãn tính đã ổn định trong vòng 3 tháng trước khi tiêm chủng (có nghĩa là bệnh không cần thay đổi điều trị đáng kể hoặc nhập viện vì bệ… |
| doc_01657 | 5 | train | Hiện tại vaccine Covid-19 của AstraZeneca đang được tiêm cho các đối tượng ưu tiên theo hướng dẫn của Bộ Y Tế. Bạn hãy liên hệ với chính quyền địa phư… |
| doc_01804 | 5 | train, dev | Theo thông tin từ Bộ Y tế, hơn 90. 000 liều vaccine Covid-19 Pfizer/BioNTech đã về đến sân bay Nội Bài vào sáng ngày 7/7/2021. Đây là lô vaccine đầu t… |
| doc_02832 | 5 | train, test | Hiện tại, Chính phủ và Bộ Y tế vẫn đang triển khai tiêm cho các đối tượng được ưu tiên, vì vậy, nếu chị thuộc diện được tiêm theo chính sách có thể đă… |
| doc_00251 | 4 | train, test | Về vấn đề cách thức đăng kí tiêm vaccine Covid-19, anh/chị cần liên hệ với các cơ sở y tế địa phương để được tư vấn và hướng dẫn cụ thể hơn.… |
| doc_08023 | 4 | test | Hiện tại, Chính phủ và Bộ Y tế vẫn đang triển khai tiêm cho các đối tượng được ưu tiên, vì vậy nếu anh thuộc diện được tiêm theo chính sách thì anh có… |
| doc_01077 | 3 | train | Hiện tại vaccine Covid-19 AstraZeneca đang được ưu tiên cho lực lượng tuyến đầu chống dịch là các bác sĩ, nhân viên y tế, người dân đang sống trong vù… |
| doc_01119 | 3 | train, test | Rất tiếc hiện nay, vaccine Covid-19 có chống chỉ định với các trường hợp phản vệ từ độ 2 trở lên với bất cứ tác nhân nào.… |

## Policy

- Raw files are read-only; no sample is removed.
- Identical answers (after cleaning) are merged into one document; every query keeps its own ground-truth answer.
- Duplicate questions and pairs are flagged only. Near-duplicates are not merged.
