# ViHealthQA – Retrieval experiments (RQ1: baselines)

Research question **RQ1**: *How well do existing retrieval methods perform on ViHealthQA?*
Baselines (to be implemented next): BM25, dense retrieval (multilingual-e5-large) and hybrid retrieval (RRF).

This README currently covers the **data preprocessing** stage, which is complete.

## 1. Setup

Python 3.10+ (tested with 3.13). From the repository root:

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate      Linux/macOS:  source .venv/bin/activate
pip install -r requirements.txt
```

The raw dataset must be in `data/raw/` (`train.csv`, `val.csv`, `test.csv`), e.g. cloned from
<https://huggingface.co/datasets/tarudesu/ViHealthQA>:

```bash
git clone https://huggingface.co/datasets/tarudesu/ViHealthQA data/raw
```

## 2. Run the preprocessing

```bash
python scripts/prepare_data.py          # all steps, ~30 s on a laptop CPU
python -m pytest tests -q               # unit tests (run from the repository root)
```

`prepare_data.py` stops at the first failing step; resume with `--from-step <name>`.
Each step can also be run on its own:

| Step | Command | Output (main files) |
|---|---|---|
| 1 Clean | `python scripts/clean_data.py` | `data/interim/samples_clean.jsonl`, `cleaning_report.md` |
| 2 Exact duplicates | `python scripts/dedup_data.py` | `data/interim/samples_dedup.jsonl`, `answers_unique.jsonl`, `dedup_report.md` |
| 3 PII scan | `python scripts/pii_scan.py` | `data/interim/pii_findings.jsonl`, `pii_report.md` |
| 4 Near duplicates | `python scripts/near_dup_report.py` | `data/interim/near_duplicate_*.jsonl`, `near_duplicate_report.md` |
| 5 Build | `python scripts/build_dataset.py` | `data/processed/corpus.jsonl`, `queries.jsonl`, `qrels.jsonl`, `query_metadata.jsonl`, `doc_sources.jsonl` |
| 7 Dev subset | `python scripts/select_dev_subset.py` | `data/processed/dev_query_ids.json` |
| 6 Validate | `python scripts/validate_data.py` | `data/processed/validation_report.md` (exit code 1 on failure) |
| 8 Statistics | `python scripts/dataset_stats.py` | `data/processed/dataset_statistics.md` |
| 8 Manifest | `python scripts/write_manifest.py` | `data/processed/manifest.json` (`corpus_version`) |

All parameters are in `configs/rq1.yaml`.

## 3. Retrieval task and data

- **Query** = question, **document** = answer. Each query has exactly **one** relevant document (its own answer), relevance 1.
- **Corpus** = all unique answers of train + dev + test (9,893 documents). Questions are never indexed.
- Splits are preserved: train 7,009 / dev 993 / test 2,013 queries. A fixed dev subset of 300 queries (seed 42) is used for development experiments; **the test split must not be used for tuning**.

File formats:

```text
corpus.jsonl   {"doc_id": "doc_00001", "text": "..."}
queries.jsonl  {"query_id": "q_00001", "text": "...", "split": "train", "original_id": "train:1"}
qrels.jsonl    {"query_id": "q_00001", "doc_id": "doc_00001", "relevance": 1}
```

`original_id` = `<split>:<raw id>` (raw ids restart at 1 in every split).

## 4. Preprocessing decisions

- The raw files are **never modified**.
- **Cleaning** (configurable, every change logged in `cleaning_events.jsonl`): HTML entities decoded; Unicode NFC; invisible characters removed; whitespace collapsed; mis-encoded look-alike characters repaired (`Ð→Đ`, `ƣ→ư`, `ß→β`, `⁄→/`); orphan combining marks removed; a space inserted after `. ? ! : ;` when a capital letter follows directly (lost line breaks), except listed abbreviations (`PGS.TS`, `TP.HCM`, `H.Pylori`, …). Case, digits, punctuation, negation and medical terms are kept; no stop-word removal.
- **Exact duplicate answers** are merged into one document; every query keeps only its own answer as relevant. Duplicate questions/pairs are flagged, not removed.
- **Near duplicates** (Jaccard ≥ 0.9 on character 5-grams) and **personal information** are reported and flagged only; no text or label is changed.
- Known data error: the answer of `train:2328` is a copy of its question (flagged `answer_equals_question`, allowed in validation).

Per-query flags for later analyses are in `data/processed/query_metadata.jsonl`; reports are in `data/interim/*.md` and `data/processed/*.md`.

## 5. Evaluation framework

Shared by all retrieval methods (`src/evaluation/`, settings in `configs/rq1.yaml → evaluation`).

- **Metrics**: Hit@1, Recall@5/10/100, MRR@10, nDCG@10 (linear gain, log2 discount; supports several and graded relevant documents). With one relevant document per query, Recall@k = Hit@k.
- **Run file** (`*_results.jsonl`, one line per query): `{"query_id", "doc_ids" (rank order), "scores", "latency_ms", "error"}`.
- Queries that are missing from a run, failed or returned nothing are **scored 0 and counted**, never dropped.
- **Latency**: one query at a time, end-to-end, first 10 queries excluded; mean / median / p95 in ms per query. Index or embedding preparation time is reported separately.
- **Statistics**: 95% bootstrap confidence interval of every mean metric; paired permutation tests between methods with Holm correction.
- **Sensitivity analysis**: `--qrels equivalent` adds, as relevant, near-duplicate documents of the gold answer that differ only in case/punctuation or form of address (main results always use the original labels).
- **Test isolation**: `evaluate_run.py` refuses the test split unless `--final` is given.

```bash
python -m pytest tests -q                                   # includes hand-computed metric cases
python scripts/make_sanity_runs.py                          # oracle + random runs on dev (pipeline check)
python scripts/evaluate_run.py --run outputs/rq1/sanity/oracle_results.jsonl --queries dev_subset   # all metrics = 1.0
python scripts/evaluate_run.py --run outputs/rq1/sanity/random_results.jsonl --queries dev          # Recall@100 ≈ 0.010
```

## 6. Baselines

| Baseline | Command (stage 2: 300 dev queries) | Notes |
|---|---|---|
| BM25 | `python scripts/run_bm25.py --queries dev_subset` | bm25s, Lucene idf, k1 = 1.5, b = 0.75, underthesea word segmentation + lower-casing |
| Dense (E5) | `python scripts/run_dense.py --queries dev_subset` | needs `requirements-dense.txt` and a GPU (Colab T4); `query:`/`passage:` prefixes, 512 tokens, normalized embeddings, exact FAISS search, fp32 |
| Hybrid (RRF) | `python scripts/run_hybrid.py --queries dev_subset` | fuses the BM25 and Dense run files of the same stage; k = 60, depth 1000 |
| Comparison | `python scripts/compare_baselines.py --queries dev_subset` | `baseline_metrics.csv`, `significance_tests.csv`, `comparison.md` |

Stage 1 uses `--queries smoke` (20 dev queries); stage 3 (final) uses `--queries test --final` and only with the frozen configuration.
On Colab: `notebooks/rq1_baselines.ipynb` with the code bundle from `python scripts/make_colab_bundle.py` (see `PARTNER_TASK.md`).

## 6b. Query expansion: KEQE and CSQE (Lei et al., EACL 2024)

| Condition | What is retrieved with | LLM calls per query |
|---|---|---|
| `bm25_keqe` | BM25, query `[q]*5 + 5 LLM passages` | 1 call, n = 5 (KEQE prompt) |
| `bm25_csqe` | BM25, query `[q]*2 + 2 LLM passages + 2 key-sentence strings` | 2 calls, n = 2 each (KEQE prompt; CSQE prompt with the BM25 top-10, one-shot) |
| `e5_csqe` | E5, mean of the query embedding and the embeddings of the 4 expansions | none extra (reuses `bm25_csqe` generations) |

Settings follow the paper and the official code (`github.com/Yibin-Lei/CSQE`) except for sampling: temperature 0.7,
top_p 0.8, top_k 20, repetition_penalty 1.05 (Qwen's recommended values) instead of temperature 1.0, because with the paper
setting Qwen often switched to Chinese (smoke runs of 20/12 and 23/12/2026). Other settings: 1024 new tokens, top-10 BM25 documents cut to 128 words (underthesea), key sentences = text in straight double
quotes, pieces joined with "\n" and lower-cased. LLM: Qwen2.5-7B-Instruct, 4-bit NF4 (`requirements-csqe.txt`, GPU).
Vietnamese prompts: `configs/csqe_prompts_vi.yaml`; one-shot example: `configs/csqe_example_vi.json`, built from the filled
template with `python scripts/build_csqe_example.py`. **Both must be marked `approved: true` before any run.**

```bash
python scripts/run_csqe.py --queries smoke --seed 1                       # stage 1 (Colab: notebooks/rq1_csqe.ipynb)
python scripts/run_csqe.py --queries dev_subset --seed 1 --cache-dir <dir> # stage 2; seeds 1, 2, 3
python scripts/compare_baselines.py --queries dev_subset --tag csqe_s1 --methods bm25 dense_e5 hybrid_rrf bm25_keqe_s1 bm25_csqe_s1 e5_csqe_s1
```

Every LLM answer is stored in `<cache-dir>/seed<seed>.jsonl` (key = model, revision, sampling parameters, exact messages,
seed, query, call): a stopped run resumes, and a finished run is re-scored without a GPU. `<name>_expansions.jsonl` keeps,
per query, the BM25 top-10, the raw LLM answers, the key sentences, the expanded query and the time split
(first round / LLM / second round). Reported latency is end-to-end and includes the LLM time.

## 7. Reproducibility

`data/processed/manifest.json` records SHA-256 hashes of the raw files, config, code and all outputs, the package versions, and a `corpus_version` id. Re-running the pipeline produces identical `corpus.jsonl`, `queries.jsonl`, `qrels.jsonl` and dev subset. Every experiment should record the `corpus_version`.
