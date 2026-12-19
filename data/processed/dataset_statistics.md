# ViHealthQA – Dataset statistics (processed)

- Generated: 2026-12-18T14:01:57+00:00
- Validation passed: True (22 checks)

## Counts

| Split | Queries | Expected | Dev subset |
|---|---|---|---|
| train | 7009 | 7009 | – |
| dev | 993 | 993 | 300 |
| test | 2013 | 2013 | – |
| **total** | 10015 | 10015 | |

Corpus: **9893 documents**; qrels: 10015 (relevant docs per query: {1: 10015}); documents shared by several queries: 90.

Documents by origin splits: train: 6900, test: 1979, dev: 971, train+test: 23, train+dev: 14, dev+test: 4, train+dev+test: 2

## Lengths (syllables)

| Text | n | mean | p50 | p90 | p95 | p99 | max |
|---|---|---|---|---|---|---|---|
| questions – train | 7009 | 23.1 | 14.0 | 51.0 | 73.0 | 120.0 | 333 |
| questions – dev | 993 | 22.3 | 14.0 | 49.6 | 68.0 | 111.1 | 212 |
| questions – test | 2013 | 23.6 | 14.0 | 53.0 | 76.0 | 131.4 | 259 |
| questions – dev subset | 300 | 23.5 | 15.0 | 54.1 | 73.2 | 113.0 | 186 |
| corpus documents | 9893 | 110.3 | 86.0 | 198.0 | 263.4 | 483.2 | 1641 |
| gold answers – train | 7009 | 109.2 | 86.0 | 196.0 | 257.0 | 472.0 | 1604 |
| gold answers – dev | 993 | 108.9 | 84.0 | 201.6 | 261.4 | 461.6 | 987 |
| gold answers – test | 2013 | 113.4 | 87.0 | 201.0 | 282.4 | 510.8 | 1641 |

Long documents: > 256 syllables: 527, > 384 syllables: 189, > 512 syllables: 87, > 1024 syllables: 14 (E5 truncates at 512 sub-word tokens; exact counts are measured in the dense step).

## Question–answer lexical overlap (%)

share of distinct lower-cased question syllables that also occur in the gold answer.

| Split | mean | p25 | p50 | p75 |
|---|---|---|---|---|
| train | 54.9 | 37.0 | 55.0 | 73.0 |
| dev | 54.5 | 36.0 | 54.0 | 73.0 |
| test | 54.3 | 38.0 | 54.0 | 71.0 |

## Vocabulary (distinct lower-cased syllables)

- corpus: 7100
- questions_train: 3310
- questions_dev: 1701
- questions_test: 2221

## Source sites

| Split | vinmec.com | vnexpress.net |
|---|---|---|
| train | 5053 | 1956 |
| dev | 716 | 277 |
| test | 1436 | 577 |

## Documented data properties (queries per split)

| Property | train | dev | test |
|---|---|---|---|
| question_in_other_splits | 13 | 5 | 10 |
| pair_in_other_splits | 6 | 5 | 3 |
| answer_in_other_splits | 59 | 20 | 29 |
| question_with_several_distinct_answers | 15 | 0 | 7 |
| gt_has_near_duplicate | 246 | 33 | 68 |
| gt_has_equivalent_variant | 117 | 16 | 35 |
| question_near_duplicate_in_other_splits | 5 | 1 | 4 |
| answer_contains_question | 26 | 5 | 8 |
| answer_equals_question | 1 | 0 | 0 |
| question_pii_other_than_age | 22 | 6 | 10 |

## Preprocessing summary

- Cleaning rules applied: {'html_unescape': 5, 'char_map': 15, 'orphan_combining_mark': 1, 'glued_sentence_split': 4801, 'glued_sentence_skipped_exception': 21}
- Rows whose answer was merged into an existing identical document: 122
- Near-duplicate answer pairs (Jaccard ≥ threshold) by class: {'case_punct_only': 59, 'addressee_only': 49, 'other': 446}
- PII scan, samples by category: {'personal_identifier': 3, 'quasi_identifier': 1097, 'professional_name': 18, 'organization_contact': 12}
