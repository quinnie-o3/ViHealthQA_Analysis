"""Standard ranking metrics for retrieval evaluation.

Definitions (ranks are 1-based; ``rel(d)`` is the graded relevance from the
qrels, documents with relevance <= 0 are non-relevant; R = set of relevant docs):

  Hit@k     1 if at least one relevant document is in the top k, else 0
  Recall@k  |R ∩ top-k| / |R|
  MRR@k     1 / rank of the first relevant document if that rank <= k, else 0
  nDCG@k    DCG@k / IDCG@k with DCG@k = Σ_{i<=k} rel(d_i) / log2(i + 1)
            (linear gain, as in trec_eval); IDCG@k is the DCG of the ideal
            ranking of the judged documents.

With exactly one relevant document per query (ViHealthQA), Recall@k = Hit@k
and MRR@k = 1 / rank of the gold answer.

A ranking may not contain the same document twice; repeated ids are ignored
after their first occurrence (and reported by ``clean_ranking``).
"""

from __future__ import annotations

import math
import re

_METRIC = re.compile(r"(hit|recall|mrr|ndcg)@(\d+)")


def parse_metric(name: str) -> tuple[str, int]:
    m = _METRIC.fullmatch(name.lower())
    if not m:
        raise ValueError(f"unknown metric '{name}' (expected hit@k, recall@k, mrr@k or ndcg@k)")
    return m.group(1), int(m.group(2))


def clean_ranking(doc_ids: list[str]) -> tuple[list[str], int]:
    """Remove repeated document ids (keep first occurrence); return (ranking, n_removed)."""
    seen, out = set(), []
    for d in doc_ids:
        if d not in seen:
            seen.add(d)
            out.append(d)
    return out, len(doc_ids) - len(out)


def first_relevant_rank(ranking: list[str], relevant: dict[str, float]) -> int | None:
    for i, d in enumerate(ranking, start=1):
        if relevant.get(d, 0) > 0:
            return i
    return None


def hit_at_k(ranking, relevant, k):
    return float(any(relevant.get(d, 0) > 0 for d in ranking[:k]))


def recall_at_k(ranking, relevant, k):
    rel = {d for d, r in relevant.items() if r > 0}
    return len(rel.intersection(ranking[:k])) / len(rel) if rel else 0.0


def mrr_at_k(ranking, relevant, k):
    r = first_relevant_rank(ranking[:k], relevant)
    return 1.0 / r if r else 0.0


def ndcg_at_k(ranking, relevant, k):
    dcg = sum(max(relevant.get(d, 0), 0) / math.log2(i + 1) for i, d in enumerate(ranking[:k], start=1))
    ideal = sorted((r for r in relevant.values() if r > 0), reverse=True)[:k]
    idcg = sum(r / math.log2(i + 1) for i, r in enumerate(ideal, start=1))
    return dcg / idcg if idcg > 0 else 0.0


FUNCS = {"hit": hit_at_k, "recall": recall_at_k, "mrr": mrr_at_k, "ndcg": ndcg_at_k}


def query_metrics(ranking: list[str], relevant: dict[str, float], metrics: list[str]) -> dict[str, float]:
    """All requested metrics for one query; ``ranking`` must already be cleaned."""
    out = {}
    for name in metrics:
        kind, k = parse_metric(name)
        out[name] = FUNCS[kind](ranking, relevant, k)
    return out
