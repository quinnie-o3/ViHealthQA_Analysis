"""Query expansion for a dense retriever, as the CSQE paper does with Contriever
(Sec. 4.2, following Gao et al., 2022): every expansion is encoded separately and the
embeddings are averaged with the original query embedding.

    v = mean( E("query: " + q), E(prefix + e_1), ..., E(prefix + e_m) )

E5 is an asymmetric model; the expansions (LLM passages and key sentences taken from
documents) are passage-like, so they are encoded with ``expansion_prefix``
("passage: " by default; configurable). Empty expansions (e.g. no quoted key
sentence) are skipped. v is L2-normalized (does not change the ranking) and searched
exactly in the same index as the Dense (E5) baseline.
"""

from __future__ import annotations

import numpy as np

from src.evaluation.latency import timer
from src.evaluation.runs import QueryResult


def averaged_query_vector(dense, query: str, expansions: list[str], expansion_prefix: str) -> tuple[np.ndarray, int]:
    texts = [dense.query_prefix + query] + [expansion_prefix + e for e in expansions if e and e.strip()]
    emb = dense._encode(texts, batch_size=len(texts))
    v = emb.mean(axis=0)
    norm = float(np.linalg.norm(v))
    return (v / norm if norm > 0 else v).astype(np.float32), len(texts) - 1


def search_averaged(dense, query_id: str, query: str, expansions: list[str], k: int,
                    expansion_prefix: str = "passage: ") -> tuple[QueryResult, int]:
    """Returns (result, number of expansions used). latency_ms = encoding + exact search."""
    try:
        with timer() as t:
            v, used = averaged_query_vector(dense, query, expansions, expansion_prefix)
            idx, scores = dense._search_vector(v, k)
        return QueryResult(query_id, [dense.doc_ids[i] for i in idx], [float(s) for s in scores], round(t(), 4)), used
    except Exception as e:  # noqa: BLE001 – recorded, never silently dropped
        return QueryResult(query_id, [], [], None, error=f"{type(e).__name__}: {e}"), 0
