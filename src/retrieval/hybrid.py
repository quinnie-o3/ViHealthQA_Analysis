"""Hybrid retrieval by Reciprocal Rank Fusion (RRF) of BM25 and dense rankings.

    RRF(d) = Σ_m 1 / (k + rank_m(d))

* rank_m(d) is the one-based rank of d in the ranking of component m, truncated
  at the candidate depth; a document absent from a component contributes 0.
* Raw BM25 scores and cosine similarities are never combined directly.
* Ties are broken deterministically: higher RRF score, then smaller doc_id.
* Latency of a hybrid query = latency of every component retrieval + fusion time
  (components assumed to run sequentially), so it is comparable with the
  single-method latencies measured under the same protocol.
"""

from __future__ import annotations

import time

from src.evaluation.runs import QueryResult


def rrf_fuse(rankings: list[list[str]], k: int = 60, depth: int | None = None) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        seen = set()
        for rank, doc in enumerate(ranking[:depth] if depth else ranking, start=1):
            if doc in seen:  # a ranking must not count a document twice
                continue
            seen.add(doc)
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))


def fuse_runs(component_runs: dict[str, dict[str, QueryResult]], query_ids: list[str], k: int, depth: int,
              output_depth: int) -> list[QueryResult]:
    """Fuse per-query component results (all components must cover every query)."""
    fused = []
    for q in query_ids:
        parts = [run.get(q) for run in component_runs.values()]
        missing = [name for name, p in zip(component_runs, parts) if p is None or p.error]
        t0 = time.perf_counter()
        ranking = rrf_fuse([p.doc_ids if p and not p.error else [] for p in parts], k, depth)[:output_depth]
        fusion_ms = (time.perf_counter() - t0) * 1000.0
        component_ms = [p.latency_ms for p in parts if p is not None]
        latency = None if missing or any(x is None for x in component_ms) else round(sum(component_ms) + fusion_ms, 4)
        error = f"component result missing or failed: {missing}" if missing else None
        fused.append(QueryResult(q, [d for d, _ in ranking], [s for _, s in ranking], latency, error))
    return fused
