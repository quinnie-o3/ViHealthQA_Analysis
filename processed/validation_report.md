# ViHealthQA – Validation report

- Generated: 2026-12-18T14:01:55+00:00
- Directory: `data\processed`
- Result: **PASSED** – 22 checks

| Check | Status | Violations | Detail | Examples |
|---|---|---|---|---|
| files_exist | ✅ pass | 0 |  |  |
| schema | ✅ pass | 0 |  |  |
| unique_doc_ids | ✅ pass | 0 |  |  |
| unique_query_ids | ✅ pass | 0 |  |  |
| unique_original_ids | ✅ pass | 0 |  |  |
| id_format | ✅ pass | 0 |  |  |
| split_values | ✅ pass | 0 |  |  |
| traceable_to_raw | ✅ pass | 0 |  |  |
| no_empty_documents | ✅ pass | 0 |  |  |
| no_empty_queries | ✅ pass | 0 |  |  |
| texts_normalized | ✅ pass | 0 |  |  |
| unique_document_texts | ✅ pass | 0 |  |  |
| questions_not_indexed | ✅ pass | 0 |  |  |
| one_qrel_per_query | ✅ pass | 0 |  |  |
| qrels_reference_existing_ids | ✅ pass | 0 |  |  |
| relevance_values | ✅ pass | 0 |  |  |
| no_orphan_documents | ✅ pass | 0 |  |  |
| metadata_consistent | ✅ pass | 0 |  |  |
| doc_sources_consistent | ✅ pass | 0 |  |  |
| split_counts | ✅ pass | 0 |  |  |
| unchanged_since_build | ✅ pass | 0 |  |  |
| dev_subset | ✅ pass | 0 |  |  |

## Documented properties (not errors)

- `queries_by_split`: {'train': 7009, 'dev': 993, 'test': 2013}
- `documents`: 9893
- `allowed_question_in_corpus`: ['train:2328']
- `questions_in_other_splits`: {'train': 13, 'dev': 5, 'test': 10}
- `pairs_in_other_splits`: {'train': 6, 'dev': 5, 'test': 3}
- `gt_has_near_duplicate`: {'train': 246, 'dev': 33, 'test': 68}
- `gt_has_equivalent_variant`: {'train': 117, 'dev': 16, 'test': 35}
- `answer_contains_question`: {'train': 26, 'dev': 5, 'test': 8}
- `question_with_pii_other_than_age`: {'train': 22, 'dev': 6, 'test': 10}
