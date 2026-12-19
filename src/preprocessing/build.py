"""Build the standardized retrieval files from the interim preprocessing outputs.

corpus.jsonl          {"doc_id", "text"}                               one per unique cleaned answer
queries.jsonl         {"query_id", "text", "split", "original_id"}     one per raw sample (all splits)
qrels.jsonl           {"query_id", "doc_id", "relevance": 1}           exactly one per query
query_metadata.jsonl  duplicate / PII / near-duplicate flags per query (kept out of queries.jsonl)
doc_sources.jsonl     provenance of every document (samples, splits, PII types)
excluded_rows.jsonl   samples left out because the question or the answer is empty

Nothing here changes texts or labels: questions/answers are the cleaned texts
from clean_data.py, doc ids come from dedup_data.py, and every query is linked
only to the answer of its own sample.
"""

from __future__ import annotations

from collections import defaultdict

import pandas as pd

QUERY_FLAG_COLUMNS = [
    "question_count", "question_dup_within_split", "question_in_other_splits",
    "question_n_distinct_answers", "answer_count", "answer_dup_within_split",
    "answer_in_other_splits", "pair_count", "pair_in_other_splits",
]


def build_files(samples: pd.DataFrame, answers: pd.DataFrame, pii: pd.DataFrame,
                nd_flags: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """samples = samples_dedup rows, answers = answers_unique rows,
    pii = pii_findings rows, nd_flags = near_duplicate_query_flags rows."""
    s = samples.copy()
    empty = s["question_empty"].astype(bool) | s["answer_empty"].astype(bool) | s["doc_id"].isna()
    excluded = s[empty].assign(
        reason=lambda d: d.apply(
            lambda r: "+".join(x for x, f in [("empty_question", r.question_empty), ("empty_answer", r.answer_empty)] if f)
            or "missing_doc_id", axis=1)
    )[["query_id", "original_id", "split", "reason"]]
    s = s[~empty]

    used_docs = set(s["doc_id"])
    corpus = answers.loc[answers["doc_id"].isin(used_docs), ["doc_id", "text"]].reset_index(drop=True)

    queries = s[["query_id", "question", "split", "original_id"]].rename(columns={"question": "text"}).reset_index(drop=True)
    qrels = s[["query_id", "doc_id"]].assign(relevance=1).reset_index(drop=True)

    # ---- PII types per (sample, field)
    pii_types: dict[tuple[str, str], set] = defaultdict(set)
    for r in pii.itertuples():
        pii_types[(r.original_id, r.field)].add(r.type)

    def sorted_types(oid, field):
        return sorted(pii_types.get((oid, field), set()))

    # ---- query metadata
    nd = nd_flags.set_index("query_id")
    meta = s[["query_id", "original_id", "split", "doc_id", "link"] + QUERY_FLAG_COLUMNS].copy()
    gold_text = s["doc_id"].map(answers.set_index("doc_id")["text"])
    meta["answer_equals_question"] = (gold_text == s["question"]).tolist()
    meta["answer_contains_question"] = [q in a for q, a in zip(s["question"], gold_text)]
    meta["question_pii_types"] = [sorted_types(o, "question") for o in meta.original_id]
    meta["gt_near_duplicate_docs"] = meta.query_id.map(nd["gt_near_duplicate_docs"])
    meta["gt_has_equivalent_variant"] = meta.query_id.map(nd["gt_has_equivalent_variant"]).astype(bool)
    meta["question_near_duplicates_other_splits"] = meta.query_id.map(nd["question_near_duplicates_other_splits"])
    meta = meta.reset_index(drop=True)

    # ---- document provenance (all samples sharing a doc have the identical cleaned text)
    doc_rows = s.groupby("doc_id", sort=False).agg(
        query_ids=("query_id", list), original_ids=("original_id", list),
    )
    split_order = list(dict.fromkeys(samples["split"]))
    doc_sources = answers.loc[answers["doc_id"].isin(used_docs), ["doc_id", "n_occurrences", "splits"]].copy()
    doc_sources["query_ids"] = doc_sources.doc_id.map(doc_rows["query_ids"])
    doc_sources["original_ids"] = doc_sources.doc_id.map(doc_rows["original_ids"])
    doc_sources["splits"] = doc_sources["splits"].map(lambda xs: sorted(xs, key=split_order.index))
    doc_sources["pii_types"] = [sorted(set().union(*(pii_types.get((o, "answer"), set()) for o in oids)))
                                for oids in doc_sources.original_ids]
    doc_sources = doc_sources.reset_index(drop=True)

    return {
        "corpus": corpus, "queries": queries, "qrels": qrels,
        "query_metadata": meta, "doc_sources": doc_sources, "excluded_rows": excluded,
    }
