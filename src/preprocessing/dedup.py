"""Exact-duplicate detection for ViHealthQA.

Policy (approved for RQ1):
* Nothing is removed. Every raw sample keeps its own row / query.
* Answers whose normalized text is identical are merged into ONE document
  (``doc_id``). All samples that share that answer point to the same doc,
  so each query keeps exactly its own ground-truth mapping.
* Duplicate questions and duplicate (question, answer) pairs, within and
  across splits, are only flagged and reported.
* Duplicates are exact string matches of the CLEANED text (output of
  clean.py: HTML decoding, NFC, character repairs, whitespace); near-duplicates
  are not merged.

IDs are deterministic: rows are ordered by split order (train, dev, test)
and then by their row position in the raw file.
"""

from __future__ import annotations

from itertools import combinations

import pandas as pd


PAIR_SEP = "\x1f"


def _group_ids(values: pd.Series, prefix: str, valid: pd.Series | None = None) -> pd.Series:
    """Ids in order of first appearance; rows where ``valid`` is False get None."""
    out = pd.Series([None] * len(values), index=values.index, dtype=object)
    mask = valid if valid is not None else pd.Series(True, index=values.index)
    codes, _ = pd.factorize(values[mask], sort=False)
    out[mask] = [f"{prefix}_{c + 1:05d}" for c in codes]
    return out


def _other_splits(t: pd.DataFrame, group_col: str, split_order: list[str]) -> list[list[str]]:
    rank = {s: i for i, s in enumerate(split_order)}
    per_group = t.dropna(subset=[group_col]).groupby(group_col)["split"].agg(
        lambda s: sorted(set(s), key=rank.get)
    )
    return [
        [] if pd.isna(g) else [x for x in per_group[g] if x != s]
        for g, s in zip(t[group_col], t["split"])
    ]


def deduplicate(df: pd.DataFrame, split_order: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (sample table with group ids and flags, unique-answer table).

    ``df`` must contain the cleaned ``question`` and ``answer`` columns plus
    ``split``, ``row_index``, ``raw_id``, ``original_id`` and ``link``.
    """
    t = df.copy()
    t["_split_rank"] = t["split"].map({s: i for i, s in enumerate(split_order)})
    t = t.sort_values(["_split_rank", "row_index"], kind="stable").reset_index(drop=True)
    t = t.drop(columns="_split_rank")

    t["question_empty"] = t["question"].eq("")
    t["answer_empty"] = t["answer"].eq("")

    t["query_id"] = [f"q_{i + 1:05d}" for i in range(len(t))]
    t["doc_id"] = _group_ids(t["answer"], "doc", ~t["answer_empty"])
    t["question_group"] = _group_ids(t["question"], "qg", ~t["question_empty"])
    pair_ok = ~(t["question_empty"] | t["answer_empty"])
    t["pair_group"] = _group_ids(t["question"] + PAIR_SEP + t["answer"], "pg", pair_ok)

    for col, name in [("doc_id", "answer"), ("question_group", "question"), ("pair_group", "pair")]:
        t[f"{name}_count"] = t.groupby(col, dropna=False)[col].transform("size").where(t[col].notna(), 0)
        within = t.groupby(["split", col], dropna=False)[col].transform("size")
        t[f"{name}_dup_within_split"] = t[col].notna() & within.gt(1)
        t[f"{name}_in_other_splits"] = _other_splits(t, col, split_order)

    t["question_n_distinct_answers"] = (
        t.groupby("question_group")["doc_id"].transform("nunique").where(t["question_group"].notna(), 0)
    )

    answers = (
        t.dropna(subset=["doc_id"])
        .groupby("doc_id", sort=False)
        .agg(
            text=("answer", "first"),
            n_occurrences=("query_id", "size"),
            query_ids=("query_id", list),
            original_ids=("original_id", list),
            splits=("split", lambda s: sorted(set(s), key=split_order.index)),
        )
        .reset_index()
    )
    return t, answers


def _redundancy(t: pd.DataFrame, col: str) -> dict:
    sub = t.dropna(subset=[col])
    sizes = sub.groupby(col).size()
    return {
        "rows": int(len(sub)),
        "unique": int(len(sizes)),
        "redundant_rows": int(len(sub) - len(sizes)),
        "duplicate_groups": int((sizes > 1).sum()),
        "rows_in_duplicate_groups": int(sizes[sizes > 1].sum()),
        "max_group_size": int(sizes.max()) if len(sizes) else 0,
    }


def build_report(t: pd.DataFrame, answers: pd.DataFrame, split_order: list[str]) -> dict:
    rep: dict = {"counts": {s: int((t.split == s).sum()) for s in split_order}}
    rep["counts"]["total"] = int(len(t))

    rep["empty_after_cleaning"] = {f: int(t[f"{f}_empty"].sum()) for f in ["question", "answer"]}

    rep["answers"] = _redundancy(t, "doc_id")
    rep["questions"] = _redundancy(t, "question_group")
    rep["pairs"] = _redundancy(t, "pair_group")

    rep["within_split_redundant_rows"] = {
        s: {
            name: _redundancy(t[t.split == s], col)["redundant_rows"]
            for name, col in [("questions", "question_group"), ("answers", "doc_id"), ("pairs", "pair_group")]
        }
        for s in split_order
    }

    rep["cross_split_shared_unique_items"] = {}
    for a, b in combinations(split_order, 2):
        A, B = t[t.split == a], t[t.split == b]
        rep["cross_split_shared_unique_items"][f"{a}-{b}"] = {
            name: len(set(A[col].dropna()) & set(B[col].dropna()))
            for name, col in [("questions", "question_group"), ("answers", "doc_id"), ("pairs", "pair_group")]
        }

    multi = t[t.question_n_distinct_answers > 1]
    rep["questions_with_multiple_distinct_answers"] = {
        "n_questions": int(multi.question_group.nunique()),
        "n_rows": int(len(multi)),
        "groups": [
            {
                "question_group": g,
                "question": grp.question.iloc[0],
                "query_ids": grp.query_id.tolist(),
                "original_ids": grp.original_id.tolist(),
                "doc_ids": grp.doc_id.tolist(),
            }
            for g, grp in multi.groupby("question_group", sort=True)
        ],
    }

    rep["eval_query_overlap_with_train"] = {}
    for s in [x for x in split_order if x != "train"]:
        sub = t[t.split == s]
        rep["eval_query_overlap_with_train"][s] = {
            "queries": int(len(sub)),
            "question_seen_in_train": int(sub.question_in_other_splits.map(lambda x: "train" in x).sum()),
            "answer_seen_in_train": int(sub.answer_in_other_splits.map(lambda x: "train" in x).sum()),
            "pair_seen_in_train": int(sub.pair_in_other_splits.map(lambda x: "train" in x).sum()),
        }

    top = answers.sort_values(["n_occurrences", "doc_id"], ascending=[False, True]).head(10)
    rep["top_duplicated_answers"] = [
        {"doc_id": r.doc_id, "n_occurrences": int(r.n_occurrences), "splits": r.splits, "preview": r.text[:150]}
        for r in top.itertuples()
        if r.n_occurrences > 1
    ]
    return rep


def render_markdown(rep: dict, meta: dict) -> str:
    L = ["# ViHealthQA – Deduplication report", ""]
    L += [f"- Generated: {meta['generated_at']}", f"- Input: `{meta['input']}` (sha256 `{meta['input_sha256'][:16]}…`)",
          "- Duplicates = exact match of the cleaned text (see cleaning_report.md).", ""]
    L += ["## Samples", "", "| Split | Rows |", "|---|---|"]
    L += [f"| {s} | {n} |" for s, n in rep["counts"].items()]
    L += ["", f"Empty after cleaning – questions: {rep['empty_after_cleaning']['question']}, answers: {rep['empty_after_cleaning']['answer']}.", ""]

    L += ["## Exact duplicates (all splits pooled)", "", "| Item | Rows | Unique | Redundant rows | Groups with >1 row | Rows in those groups | Max group size |", "|---|---|---|---|---|---|---|"]
    for name in ["answers", "questions", "pairs"]:
        v = rep[name]
        L.append(f"| {name} | {v['rows']} | {v['unique']} | {v['redundant_rows']} | {v['duplicate_groups']} | {v['rows_in_duplicate_groups']} | {v['max_group_size']} |")
    L += ["", f"**Corpus size after merging identical answers: {rep['answers']['unique']} documents.**", ""]

    L += ["## Redundant rows within each split", "", "| Split | Questions | Answers | (Q, A) pairs |", "|---|---|---|---|"]
    for s, v in rep["within_split_redundant_rows"].items():
        L.append(f"| {s} | {v['questions']} | {v['answers']} | {v['pairs']} |")
    L += ["", "## Unique items shared across splits", "", "| Splits | Questions | Answers | (Q, A) pairs |", "|---|---|---|---|"]
    for k, v in rep["cross_split_shared_unique_items"].items():
        L.append(f"| {k} | {v['questions']} | {v['answers']} | {v['pairs']} |")
    L += ["", "## Dev/test queries that overlap with train", "", "| Split | Queries | Question seen in train | Answer seen in train | Pair seen in train |", "|---|---|---|---|---|"]
    for s, v in rep["eval_query_overlap_with_train"].items():
        L.append(f"| {s} | {v['queries']} | {v['question_seen_in_train']} | {v['answer_seen_in_train']} | {v['pair_seen_in_train']} |")
    L += ["", "These queries are kept and flagged (`*_in_other_splits`) so results can also be reported on a de-duplicated subset.", ""]

    m = rep["questions_with_multiple_distinct_answers"]
    L += ["## Identical questions with different answers", "", f"{m['n_questions']} questions ({m['n_rows']} rows). Each row stays a separate query with only its own answer as relevant; this is a known source of incomplete relevance labels.", "", "| Question group | Question (truncated) | Query IDs | Doc IDs |", "|---|---|---|---|"]
    for g in m["groups"]:
        q = g["question"][:80].replace("|", "\\|")
        L.append(f"| {g['question_group']} | {q} | {', '.join(g['query_ids'])} | {', '.join(g['doc_ids'])} |")
    L += ["", "## Most frequent duplicated answers", "", "| Doc ID | Occurrences | Splits | Preview |", "|---|---|---|---|"]
    for a in rep["top_duplicated_answers"]:
        p = a["preview"].replace("|", "\\|")
        L.append(f"| {a['doc_id']} | {a['n_occurrences']} | {', '.join(a['splits'])} | {p}… |")
    L += ["", "## Policy", "", "- Raw files are read-only; no sample is removed.",
          "- Identical answers (after cleaning) are merged into one document; every query keeps its own ground-truth answer.",
          "- Duplicate questions and pairs are flagged only. Near-duplicates are not merged.", ""]
    return "\n".join(L)
