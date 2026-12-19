"""Dense retrieval logic (with a fake encoder – no model download) and RRF fusion."""

import sys
import zlib
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.runs import QueryResult  # noqa: E402
from src.retrieval.dense import DenseRetriever  # noqa: E402
from src.retrieval.hybrid import fuse_runs, rrf_fuse  # noqa: E402

DOCS = ["sốt cao uống thuốc hạ sốt", "đau đầu nghỉ ngơi", "sốt kéo dài đi khám", "ho khan uống nước ấm"]
IDS = ["doc_00001", "doc_00002", "doc_00003", "doc_00004"]


class FakeTokenizer:
    def __call__(self, texts, add_special_tokens=True, truncation=False):
        return {"input_ids": [[0] * (len(t.split()) + 2) for t in texts]}


class FakeEncoder:
    """Deterministic bag-of-syllables vectors; records every input text."""
    tokenizer = FakeTokenizer()

    def __init__(self):
        self.seen = []

    def encode(self, texts, batch_size=32, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False):
        self.seen += list(texts)
        out = np.zeros((len(texts), 64), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in t.split()[1:]:  # skip the "query:"/"passage:" prefix word
                out[i, zlib.crc32(w.encode()) % 64] += 1.0  # deterministic across runs
        if normalize_embeddings:
            out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
        return out


def make(index="numpy", **kw):
    return DenseRetriever(IDS, max_seq_length=8, index=index, encoder=FakeEncoder(), **kw).build(DOCS)


def test_prefixes_and_truncation_stats():
    r = make()
    assert all(t.startswith("passage: ") for t in r.encoder.seen)
    r.search("q1", "sốt cao", 4)
    assert r.encoder.seen[-1] == "query: sốt cao"
    assert r.stats["docs_truncated"] == 1  # fake lengths (words + "passage:" + 2 special): 9, 7, 8, 8 -> only doc 1 > 8
    assert r.stats["embedding_dim"] == 64


def test_ranking_equals_brute_force_cosine():
    r = make()
    res = r.search("q1", "sốt kéo dài", 4)
    q = r.encoder.encode(["query: sốt kéo dài"])[0]
    exp = sorted(range(4), key=lambda i: (-float(r.doc_emb[i] @ q), i))
    assert res.doc_ids == [IDS[i] for i in exp]
    assert res.scores == sorted(res.scores, reverse=True) and res.latency_ms is not None


def test_faiss_and_numpy_agree():
    pytest.importorskip("faiss")
    a, b = make("numpy"), make("faiss")
    for q in ["sốt cao", "uống nước", "đau đầu"]:
        assert a.search("q", q, 3).doc_ids == b.search("q", q, 3).doc_ids


def test_ties_broken_by_doc_id():
    r = make()
    res = r.search("q1", "", 4)  # empty query -> zero vector -> all scores 0 -> doc_id order
    assert res.doc_ids == IDS


def test_embedding_cache(tmp_path):
    r1 = DenseRetriever(IDS, index="numpy", encoder=FakeEncoder()).build(DOCS, cache_dir=tmp_path)
    assert r1.timings["corpus_encoding_cached"] is False
    enc = FakeEncoder()
    r2 = DenseRetriever(IDS, index="numpy", encoder=enc).build(DOCS, cache_dir=tmp_path)
    assert r2.timings["corpus_encoding_cached"] is True and enc.seen == []
    assert np.array_equal(r1.doc_emb, r2.doc_emb)


def test_rrf_hand_computed():
    k = 60
    fused = dict(rrf_fuse([["a", "b", "c"], ["b", "d"]], k))
    assert fused["a"] == pytest.approx(1 / 61)
    assert fused["b"] == pytest.approx(1 / 62 + 1 / 61)
    assert fused["c"] == pytest.approx(1 / 63)
    assert fused["d"] == pytest.approx(1 / 62)
    assert [d for d, _ in rrf_fuse([["a", "b", "c"], ["b", "d"]], k)] == ["b", "a", "d", "c"]


def test_rrf_depth_ties_and_duplicates():
    assert [d for d, _ in rrf_fuse([["x", "y"], ["y", "x"]], 60)] == ["x", "y"]  # equal scores -> doc id order
    assert dict(rrf_fuse([["a", "b", "c"]], 60, depth=2)).keys() == {"a", "b"}
    assert dict(rrf_fuse([["a", "a", "b"]], 60))["b"] == pytest.approx(1 / 63)  # repeated id ignored, rank kept


def test_fuse_runs_latency_and_missing_component():
    bm = {"q1": QueryResult("q1", ["a", "b"], [2, 1], 1.0), "q2": QueryResult("q2", ["a"], [1], 1.0)}
    de = {"q1": QueryResult("q1", ["b", "c"], [0.9, 0.8], 10.0), "q2": QueryResult("q2", [], [], None, error="oom")}
    out = {r.query_id: r for r in fuse_runs({"bm25": bm, "dense": de}, ["q1", "q2"], 60, 1000, 1000)}
    assert out["q1"].doc_ids == ["b", "a", "c"] and out["q1"].latency_ms >= 11.0 and out["q1"].error is None
    assert out["q2"].error and out["q2"].latency_ms is None
