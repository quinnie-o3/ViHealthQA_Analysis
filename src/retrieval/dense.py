"""Dense retrieval with a pretrained multilingual embedding model (no fine-tuning).

Default: intfloat/multilingual-e5-large with SentenceTransformers.
* Inputs follow the model card: "query: <question>" and "passage: <answer>".
* Inputs longer than ``max_seq_length`` tokens (incl. special tokens) are truncated;
  the number of truncated documents is measured and reported.
* Embeddings are L2-normalized; similarity = inner product = cosine similarity.
* Search is exact (FAISS IndexFlatIP, or NumPy matrix product): no approximation.
* Document embeddings are cached on disk, keyed by model, revision, settings and corpus.
* Top-k ties are broken deterministically (higher score, then smaller doc_id).

The encoder can be injected (``encoder=``) so that the logic is testable without
downloading the model.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np

from src.evaluation.latency import timer
from src.evaluation.runs import QueryResult


def resolve_revision(model: str, revision: str | None) -> str | None:
    """Commit hash of the model on the Hugging Face Hub (recorded for reproducibility)."""
    if revision:
        return revision
    try:
        from huggingface_hub import HfApi

        return HfApi().model_info(model).sha
    except Exception:  # noqa: BLE001 – offline or hub unavailable: recorded as unknown
        return None


class DenseRetriever:
    def __init__(self, doc_ids: list[str], model: str = "intfloat/multilingual-e5-large", revision: str | None = None,
                 max_seq_length: int = 512, query_prefix: str = "query: ", passage_prefix: str = "passage: ",
                 normalize: bool = True, batch_size: int = 32, dtype: str = "float32", device: str = "auto",
                 index: str = "faiss", encoder=None):
        if list(doc_ids) != sorted(doc_ids):
            raise ValueError("doc_ids must be sorted so that index order = doc_id order (tie-breaking)")
        self.doc_ids = list(doc_ids)
        self.model_name, self.revision = model, revision
        self.max_seq_length, self.query_prefix, self.passage_prefix = max_seq_length, query_prefix, passage_prefix
        self.normalize, self.batch_size, self.dtype, self.index_kind = normalize, batch_size, dtype, index
        self.device = device
        self.encoder = encoder
        self.timings: dict = {}
        self.stats: dict = {}

    # ----------------------------------------------------------------- model
    def load(self) -> "DenseRetriever":
        if self.encoder is None:
            import torch
            from sentence_transformers import SentenceTransformer

            device = ("cuda" if torch.cuda.is_available() else "cpu") if self.device == "auto" else self.device
            self.revision = resolve_revision(self.model_name, self.revision)
            t0 = time.perf_counter()
            enc = SentenceTransformer(self.model_name, device=device, revision=self.revision)
            if self.dtype == "float16":
                enc = enc.half()
            enc.max_seq_length = self.max_seq_length
            self.encoder = enc
            self.device = device
            self.timings["model_load_s"] = round(time.perf_counter() - t0, 3)
        return self

    def _encode(self, texts: list[str], batch_size: int, progress: bool = False) -> np.ndarray:
        emb = self.encoder.encode(texts, batch_size=batch_size, normalize_embeddings=self.normalize,
                                  convert_to_numpy=True, show_progress_bar=progress)
        return np.ascontiguousarray(emb, dtype=np.float32)

    def truncation_stats(self, texts: list[str]) -> dict:
        tok = getattr(self.encoder, "tokenizer", None)
        if tok is None:
            return {}
        lengths = np.array([len(ids) for ids in tok([self.passage_prefix + t for t in texts], add_special_tokens=True,
                                                     truncation=False)["input_ids"]])
        return {"max_seq_length": self.max_seq_length,
                "docs_truncated": int((lengths > self.max_seq_length).sum()),
                "docs_truncated_pct": round(100 * float((lengths > self.max_seq_length).mean()), 2),
                "doc_tokens_mean": round(float(lengths.mean()), 1), "doc_tokens_p95": int(np.percentile(lengths, 95)),
                "doc_tokens_max": int(lengths.max())}

    # ----------------------------------------------------------------- index
    def _cache_key(self, texts: list[str]) -> str:
        payload = json.dumps([self.model_name, self.revision, self.max_seq_length, self.passage_prefix, self.normalize,
                              self.dtype, hashlib.sha256("\x1e".join(texts).encode()).hexdigest()])
        return hashlib.sha256(payload.encode()).hexdigest()[:16]

    def build(self, texts: list[str], cache_dir: Path | None = None) -> "DenseRetriever":
        if len(texts) != len(self.doc_ids):
            raise ValueError("texts and doc_ids differ in length")
        self.load()
        self.stats.update(self.truncation_stats(texts))
        cache = cache_dir / f"doc_emb_{self._cache_key(texts)}.npy" if cache_dir else None
        if cache and cache.exists():
            self.doc_emb = np.load(cache)
            self.timings.update({"corpus_encoding_s": None, "corpus_encoding_cached": True})
        else:
            t0 = time.perf_counter()
            self.doc_emb = self._encode([self.passage_prefix + t for t in texts], self.batch_size, progress=True)
            self.timings.update({"corpus_encoding_s": round(time.perf_counter() - t0, 3), "corpus_encoding_cached": False})
            if cache:
                cache.parent.mkdir(parents=True, exist_ok=True)
                np.save(cache, self.doc_emb)
                (cache.with_suffix(".json")).write_text(json.dumps(
                    {"model": self.model_name, "revision": self.revision, "max_seq_length": self.max_seq_length,
                     "passage_prefix": self.passage_prefix, "normalize": self.normalize, "dtype": self.dtype,
                     "shape": list(self.doc_emb.shape), "doc_ids_first_last": [self.doc_ids[0], self.doc_ids[-1]]}, indent=2))
        self.stats["embedding_dim"] = int(self.doc_emb.shape[1])
        self.stats["documents"] = int(self.doc_emb.shape[0])
        t0 = time.perf_counter()
        if self.index_kind == "faiss":
            import faiss

            self.index = faiss.IndexFlatIP(self.doc_emb.shape[1])
            self.index.add(self.doc_emb)
        elif self.index_kind != "numpy":
            raise ValueError(f"unknown index '{self.index_kind}'")
        self.timings["index_build_s"] = round(time.perf_counter() - t0, 3)
        return self

    # -------------------------------------------------------------- retrieve
    def _search_vector(self, q: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
        k = min(k, len(self.doc_ids))
        extra = min(len(self.doc_ids), k + 16)  # a few more, so ties at the boundary can be ordered
        if self.index_kind == "faiss":
            scores, idx = self.index.search(q.reshape(1, -1), extra)
            scores, idx = scores[0], idx[0]
            keep = idx >= 0
            scores, idx = scores[keep], idx[keep]
        else:
            all_scores = self.doc_emb @ q
            idx = np.argpartition(-all_scores, extra - 1)[:extra] if extra < all_scores.size else np.arange(all_scores.size)
            scores = all_scores[idx]
        order = np.lexsort((idx, -scores))[:k]
        return idx[order], scores[order]

    def search(self, query_id: str, query: str, k: int) -> QueryResult:
        """End-to-end retrieval for one query (query encoding + exact search + top-k), timed."""
        try:
            with timer() as t:
                q = self._encode([self.query_prefix + query], batch_size=1)[0]
                idx, scores = self._search_vector(q, k)
            return QueryResult(query_id, [self.doc_ids[i] for i in idx], [float(s) for s in scores], round(t(), 4))
        except Exception as e:  # noqa: BLE001 – recorded, never silently dropped
            return QueryResult(query_id, [], [], None, error=f"{type(e).__name__}: {e}")

    def describe(self) -> dict:
        info = {"model": self.model_name, "revision": self.revision, "max_seq_length": self.max_seq_length,
                "query_prefix": self.query_prefix, "passage_prefix": self.passage_prefix, "normalize": self.normalize,
                "similarity": "inner product of L2-normalized embeddings (cosine)", "search": f"exact ({self.index_kind})",
                "batch_size": self.batch_size, "dtype": self.dtype, "device": self.device, "stats": self.stats,
                "timings": self.timings}
        for pkg in ("sentence_transformers", "transformers", "torch", "faiss"):
            try:
                info[f"{pkg}_version"] = __import__(pkg).__version__
            except Exception:  # noqa: BLE001
                pass
        return info
