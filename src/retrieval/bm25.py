"""BM25 sparse retrieval with bm25s.

Scoring (``method``):
  lucene     idf = ln(1 + (N - n + 0.5) / (n + 0.5))   (always positive; Lucene/Anserini)
  robertson  idf = ln((N - n + 0.5) / (n + 0.5))       (original BM25; bm25s sets negative idf to 0)
  tf part    tf * (k1 + 1) / (tf + k1 * (1 - b + b * |d| / avgdl))  (constant factors do not change rankings)

For every query the full score vector is computed and the top-k documents are
selected with deterministic tie-breaking (higher score first, then smaller
doc_id). Documents with score 0 (no query term) are not returned.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np

from src.evaluation.latency import timer
from src.evaluation.runs import QueryResult

from .tokenize import VietnameseTokenizer


def top_k(scores: np.ndarray, k: int, min_score: float | None = 0.0) -> np.ndarray:
    """Indices of the k best scores, ties broken by smaller index (= smaller doc_id)."""
    idx = np.flatnonzero(scores > min_score) if min_score is not None else np.arange(scores.size)
    if idx.size > k:
        kth = np.partition(scores[idx], -k)[-k]
        idx = idx[scores[idx] >= kth]  # keeps all ties at the boundary
    order = np.lexsort((idx, -scores[idx]))
    return idx[order][:k]


class BM25Retriever:
    def __init__(self, doc_ids: list[str], tokenizer: VietnameseTokenizer, k1: float = 1.5, b: float = 0.75,
                 method: str = "lucene"):
        if list(doc_ids) != sorted(doc_ids):
            raise ValueError("doc_ids must be sorted so that index order = doc_id order (tie-breaking)")
        self.doc_ids, self.tokenizer = list(doc_ids), tokenizer
        self.k1, self.b, self.method = k1, b, method
        self.timings: dict[str, float] = {}

    # ----------------------------------------------------------------- index
    def tokenize_corpus(self, texts: list[str], cache_dir: Path | None = None) -> list[list[str]]:
        key = hashlib.sha256(json.dumps([self.tokenizer.describe(), texts], ensure_ascii=False).encode()).hexdigest()[:16]
        cache = cache_dir / f"corpus_tokens_{key}.jsonl" if cache_dir else None
        if cache and cache.exists():
            with open(cache, encoding="utf-8") as f:
                tokens = [json.loads(line) for line in f]
            self.timings["corpus_tokenization_s"] = None
            self.timings["corpus_tokenization_cached"] = True
            return tokens
        t0 = time.perf_counter()
        tokens = [self.tokenizer(t) for t in texts]
        self.timings["corpus_tokenization_s"] = round(time.perf_counter() - t0, 3)
        self.timings["corpus_tokenization_cached"] = False
        if cache:
            cache.parent.mkdir(parents=True, exist_ok=True)
            with open(cache, "w", encoding="utf-8", newline="\n") as f:
                for t in tokens:
                    f.write(json.dumps(t, ensure_ascii=False) + "\n")
        return tokens

    def build(self, texts: list[str], cache_dir: Path | None = None) -> "BM25Retriever":
        import bm25s

        if len(texts) != len(self.doc_ids):
            raise ValueError("texts and doc_ids differ in length")
        corpus_tokens = self.tokenize_corpus(texts, cache_dir)
        t0 = time.perf_counter()
        self.index = bm25s.BM25(k1=self.k1, b=self.b, method=self.method)
        self.index.index(corpus_tokens, show_progress=False)
        self.timings["index_build_s"] = round(time.perf_counter() - t0, 3)
        lengths = [len(t) for t in corpus_tokens]
        self.stats = {"documents": len(lengths), "vocabulary": len(self.index.vocab_dict),
                      "avg_doc_tokens": round(float(np.mean(lengths)), 2), "empty_docs": int(sum(n == 0 for n in lengths))}
        return self

    # -------------------------------------------------------------- retrieve
    def scores(self, query: str) -> np.ndarray:
        tokens = self.tokenizer(query)
        if not tokens:
            return np.zeros(len(self.doc_ids), dtype=np.float32)
        return np.asarray(self.index.get_scores(tokens), dtype=np.float32)

    def search(self, query_id: str, query: str, k: int) -> QueryResult:
        """End-to-end retrieval for one query (tokenization + scoring + top-k), timed."""
        try:
            with timer() as t:
                s = self.scores(query)
                idx = top_k(s, k)
            return QueryResult(query_id, [self.doc_ids[i] for i in idx], [float(s[i]) for i in idx], round(t(), 4))
        except Exception as e:  # noqa: BLE001 – recorded, never silently dropped
            return QueryResult(query_id, [], [], None, error=f"{type(e).__name__}: {e}")

    def describe(self) -> dict:
        import bm25s

        return {"library": "bm25s", "bm25s_version": bm25s.__version__, "k1": self.k1, "b": self.b,
                "method": self.method, "tokenizer": self.tokenizer.describe(), "index": getattr(self, "stats", {}),
                "timings": self.timings}
