"""BM25 scoring checked against the textbook formula; tokenizer and tie-breaking."""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("bm25s")
from src.retrieval.bm25 import BM25Retriever, top_k  # noqa: E402
from src.retrieval.tokenize import VietnameseTokenizer  # noqa: E402

DOCS = ["sốt cao uống thuốc hạ sốt", "đau đầu nghỉ ngơi", "sốt kéo dài đi khám bác sĩ ngay", "ho khan uống nước ấm"]
IDS = ["doc_00001", "doc_00002", "doc_00003", "doc_00004"]


def manual_bm25(query, docs, k1=1.5, b=0.75, method="lucene"):
    toks = [d.split() for d in docs]
    N, avgdl = len(toks), sum(map(len, toks)) / len(toks)
    out = []
    for d in toks:
        s = 0.0
        for t in set(query.split()):
            n = sum(t in x for x in toks)
            if n == 0:
                continue
            idf = math.log(1 + (N - n + 0.5) / (n + 0.5)) if method == "lucene" else max(0.0, math.log((N - n + 0.5) / (n + 0.5)))
            tf = d.count(t)
            s += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(d) / avgdl))
        out.append(s)
    return np.array(out)


@pytest.mark.parametrize("method", ["lucene", "robertson"])
def test_scores_match_formula_up_to_constant(method):
    r = BM25Retriever(IDS, VietnameseTokenizer("syllable"), method=method).build(DOCS)
    got = r.scores("sốt uống thuốc")
    exp = manual_bm25("sốt uống thuốc", DOCS, method=method)
    nz = exp > 0
    assert (got > 0).tolist() == nz.tolist()
    ratio = got[nz] / exp[nz]
    assert np.allclose(ratio, ratio[0], rtol=1e-5)  # same ranking; only a constant factor may differ


def test_search_ranking_and_result_fields():
    r = BM25Retriever(IDS, VietnameseTokenizer("syllable")).build(DOCS)
    res = r.search("q1", "Sốt cao", 10)
    assert res.doc_ids[0] == "doc_00001" and "doc_00002" not in res.doc_ids  # zero-score docs not returned
    assert res.scores == sorted(res.scores, reverse=True) and res.latency_ms is not None and res.error is None
    assert r.search("q2", "!!!", 10).doc_ids == []


def test_top_k_deterministic_ties():
    s = np.array([1.0, 3.0, 3.0, 0.0, 3.0, 2.0])
    assert top_k(s, 2).tolist() == [1, 2]
    assert top_k(s, 10).tolist() == [1, 2, 4, 5, 0]
    assert top_k(s, 10, min_score=None).tolist() == [1, 2, 4, 5, 0, 3]


def test_tokenizers():
    syl = VietnameseTokenizer("syllable")
    assert syl("Không SỐT, liều 2,5 mg !") == ["không", "sốt,", "liều", "2,5", "mg"]
    ut = pytest.importorskip("underthesea") and VietnameseTokenizer("underthesea")
    toks = ut("Bệnh nhân không bị viêm gan B, liều 2,5 mg/ngày.")
    assert "bệnh_nhân" in toks and "không" in toks and "2,5" in toks
    assert not any(t in {",", ".", "/"} for t in toks)


def test_doc_ids_must_be_sorted():
    with pytest.raises(ValueError):
        BM25Retriever(["doc_00002", "doc_00001"], VietnameseTokenizer("syllable"))
