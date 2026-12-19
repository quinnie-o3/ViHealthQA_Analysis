# ViHealthQA – Near-duplicate report

- Generated: 2026-12-18T14:01:48+00:00 (runtime 16.3 s)
- Similarity: exact Jaccard over character 5-grams of lower-cased text, all pairs (no approximation).
- Threshold for pair lists and flags: **0.9**.
- **Report only:** no document is merged and no relevance label is added.

Classes: `case_punct_only` = identical after lower-casing and removing punctuation/spaces; `addressee_only` = identical after also collapsing forms of address (anh, chị, bạn, em …); `other` = any other difference – not shown to be equivalent (ranges from a dropped word to a different medical fact, e.g. a different allergen or disease in a templated answer). A high Jaccard score does not imply the same medical content.

## Answers (corpus documents)

| Jaccard ≥ | Pairs |
|---|---|
| 0.8 | 1595 |
| 0.85 | 1036 |
| 0.9 | 554 |
| 0.95 | 172 |
| 0.99 | 17 |

At 0.9: **554 pairs** involving 292 of 9893 documents, forming 78 clusters (largest: 38 documents).

| Class | Pairs |
|---|---|
| case_punct_only | 59 |
| addressee_only | 49 |
| other | 446 |

Cluster sizes: 2 docs ×48, 3 docs ×11, 4 docs ×6, 5 docs ×4, 6 docs ×1, 7 docs ×3, 8 docs ×1, 11 docs ×1, 15 docs ×1, 20 docs ×1, 38 docs ×1

Pairs by splits of the two documents: train: 258, train-test: 161, train-dev: 84, dev-test: 20, train-dev-test: 18, test: 7, dev: 6

## Impact on queries

| Split | Queries | Ground-truth doc has a near-duplicate | … of class case/addressee only | Question has a near-duplicate in train |
|---|---|---|---|---|
| train | 7009 | 246 | 117 | – |
| dev | 993 | 33 | 16 | 1 |
| test | 2013 | 68 | 35 | 4 |

For these queries a retriever may rank a near-identical answer above the labelled one and be scored as a miss. Flags are stored in `near_duplicate_query_flags.jsonl` for sensitivity analyses.

## Questions

Non-identical question pairs with Jaccard ≥ 0.9: 12 (case_punct_only: 3, addressee_only: 0, other: 9).

Cross-split pairs: train-dev: 1, train-test: 4, dev-test: 0

## Examples – answers

### case_punct_only

| Doc A | Doc B | Jaccard | Changed spans | Differences (A → B) |
|---|---|---|---|---|
| doc_00597 (train) | doc_01657 (train) | 1.000 | 1 | [khách → Khách] |
| doc_02208 (train) | doc_06779 (train) | 1.000 | 3 | [Chính → chính]; [anh/chị → Anh/Chị]; [Anh/Chị → anh/chị] |
| doc_04256 (train) | doc_07011 (dev) | 0.993 | 2 | [dạ dày. → dạdày.]; [antabuse) → antabuse).] |
| doc_01074 (train) | doc_08951 (test) | 0.982 | 1 | [IVF → IVF,] |
| doc_00288 (train) | doc_07183 (dev) | 0.977 | 2 | [tế. → Tế.]; [VNVC, ngay → VNVC. Ngay] |
| doc_01295 (train) | doc_05745 (train) | 0.972 | 1 | [nhiên, → nhiên] |
| doc_01657 (train) | doc_06930 (train) | 0.959 | 3 | [tại → tại,]; [ra → ra,]; [Khách → khách] |
| doc_05106 (train) | doc_08036 (test) | 0.944 | 2 | [chính → Chính]; [anh/chị → anh, chị] |

### addressee_only

| Doc A | Doc B | Jaccard | Changed spans | Differences (A → B) |
|---|---|---|---|---|
| doc_01379 (train) | doc_07367 (dev) | 0.979 | 2 | [chị → anh/chị]; [chị → anh/chị] |
| doc_00243 (train) | doc_01949 (train) | 0.970 | 4 | [anh/chị → anh]; [anh/chị → anh]; [như: → như] (+1 more) |
| doc_01786 (train) | doc_01835 (train) | 0.959 | 1 | [chị → bạn] |
| doc_07001 (dev) | doc_09656 (test) | 0.957 | 2 | [ra, → ra]; [chị → anh] |
| doc_02504 (train) | doc_06534 (train) | 0.954 | 1 | [anh/chị → chị] |
| doc_06917 (train) | doc_08023 (test) | 0.951 | 2 | [bạn → anh]; [bạn → anh] |
| doc_02293 (train,test) | doc_07001 (dev) | 0.933 | 3 | [chị → anh]; [ra → ra,]; [vụ. → vụ,] |
| doc_03253 (train) | doc_06917 (train) | 0.919 | 3 | [chị → bạn]; [chị → bạn]; [chị → anh] |

### other

| Doc A | Doc B | Jaccard | Changed spans | Differences (A → B) |
|---|---|---|---|---|
| doc_00288 (train) | doc_08137 (test) | 1.000 | 1 | [ → Ngoài ra, nếu bạn chưa thuộc nhóm đối tượng ưu tiên theo NĐ ] |
| doc_04380 (train) | doc_05114 (train) | 0.963 | 4 | [latex, dị ứng → ]; [trùng. . . → trùng v. v.]; [thức, . → thức.] (+1 more) |
| doc_03906 (train) | doc_04380 (train) | 0.948 | 5 | [ → . là những người]; [anh/chị → chị]; [như: → như] (+2 more) |
| doc_01657 (train) | doc_08137 (test) | 0.937 | 6 | [tại → tại,]; [Tế. → tế.]; [ra → ra,] (+3 more) |
| doc_03165 (train) | doc_03384 (train) | 0.929 | 3 | [tiên. Vì → tiên, vì]; [thì chị → ]; [ra, → ra] |
| doc_02360 (train) | doc_06654 (train) | 0.921 | 1 | [ → như viêm gan B] |
| doc_02832 (train,test) | doc_03165 (train) | 0.915 | 4 | [tiên, vì → tiên. Vì]; [ → thì chị]; [ra → ra,] (+1 more) |
| doc_00457 (train) | doc_04003 (train) | 0.907 | 4 | [ → anh/chị]; [anh, chị → ]; [ → anh/chị] (+1 more) |

## Examples – train/test question pairs

| Query A | Query B | Jaccard | Class | Differences (A → B) |
|---|---|---|---|---|
| train:1445 | test:1701 | 0.948 | other | [ → Nhờ bác sĩ hướng dẫn.] |
| train:2796 | test:1083 | 0.933 | other | [là → do]; [rất → ] |
| train:1932 | test:456 | 0.932 | other | [ → nhỏ] |
| train:6718 | test:609 | 0.924 | other | [không? → không ạ?] |
