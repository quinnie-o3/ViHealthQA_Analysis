"""Evaluate a run against qrels on a fixed list of queries, and compare runs.

Rules:
* Every query in ``query_ids`` is evaluated. A query missing from the run, or
  whose retrieval failed (``error``), or that returned nothing, is scored 0 on
  every metric and counted – never silently dropped.
* Queries without any relevant document in the qrels cannot be scored; they are
  excluded and counted (none exist in ViHealthQA).
* Repeated document ids in a ranking are ignored after their first occurrence
  and counted.
"""

from __future__ import annotations

from itertools import combinations

import pandas as pd

from .metrics import clean_ranking, first_relevant_rank, parse_metric, query_metrics
from .runs import QueryResult
from .stats import bootstrap_ci, holm, paired_permutation_test


def evaluate_run(run: dict[str, QueryResult], qrels: dict[str, dict[str, float]], query_ids: list[str],
                 metrics: list[str]) -> tuple[pd.DataFrame, dict]:
    for m in metrics:
        parse_metric(m)
    rows, no_qrels = [], []
    for q in query_ids:
        relevant = {d: r for d, r in qrels.get(q, {}).items() if r > 0}
        if not relevant:
            no_qrels.append(q)
            continue
        res = run.get(q)
        if res is None:
            status, ranking, dups = "missing", [], 0
        elif res.error:
            status, ranking, dups = "error", [], 0
        else:
            ranking, dups = clean_ranking(res.doc_ids)
            status = "ok" if ranking else "empty"
        row = {"query_id": q, "status": status, "n_returned": len(ranking), "duplicates_removed": dups,
               "first_relevant_rank": first_relevant_rank(ranking, relevant),
               "latency_ms": None if res is None else res.latency_ms}
        row.update(query_metrics(ranking, relevant, metrics))
        rows.append(row)
    per_query = pd.DataFrame(rows)
    status = per_query["status"].value_counts().to_dict() if len(per_query) else {}
    summary = {
        "n_queries_requested": len(query_ids),
        "n_queries_scored": len(per_query),
        "n_without_relevant_docs": len(no_qrels),
        "status_counts": {k: int(v) for k, v in status.items()},
        "duplicates_removed": int(per_query["duplicates_removed"].sum()) if len(per_query) else 0,
        "extra_queries_in_run": len(set(run) - set(query_ids)),
        "metrics": {m: float(per_query[m].mean()) if len(per_query) else float("nan") for m in metrics},
    }
    return per_query, summary


def add_confidence_intervals(summary: dict, per_query: pd.DataFrame, metrics: list[str],
                             n_resamples: int, level: float, seed: int) -> dict:
    summary["confidence_level"] = level
    summary["ci"] = {m: bootstrap_ci(per_query[m].to_numpy(), n_resamples, 1 - level, seed) for m in metrics}
    return summary


def recall_curve(per_query_rank: pd.Series, ks: list[int]) -> dict[int, float]:
    """Hit@k (= Recall@k with one relevant doc) from first-relevant ranks, for many k at once."""
    r = per_query_rank.astype("float")
    return {k: float(((r <= k) & r.notna()).mean()) for k in ks}


def compare_methods(per_query: dict[str, pd.DataFrame], metrics: list[str], n_resamples: int,
                    seed: int) -> pd.DataFrame:
    """Pairwise paired permutation tests for every metric, Holm-adjusted per metric."""
    names = list(per_query)
    ids = per_query[names[0]]["query_id"].tolist()
    for n in names[1:]:
        if per_query[n]["query_id"].tolist() != ids:
            raise ValueError(f"method '{n}' was evaluated on different queries")
    rows = []
    for m in metrics:
        tests = {}
        for a, b in combinations(names, 2):
            tests[(a, b)] = paired_permutation_test(per_query[a][m], per_query[b][m], n_resamples, seed)
        adj = holm({f"{a}|{b}": t["p_value"] for (a, b), t in tests.items()})
        for (a, b), t in tests.items():
            rows.append({"metric": m, "method_a": a, "method_b": b, "mean_a": t["mean_a"], "mean_b": t["mean_b"],
                         "diff_a_minus_b": t["mean_diff"], "p_value": t["p_value"], "p_holm": adj[f"{a}|{b}"], "n": t["n"]})
    return pd.DataFrame(rows)
