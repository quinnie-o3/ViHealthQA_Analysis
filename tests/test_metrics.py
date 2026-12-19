"""Metric definitions checked against hand-computed values and (if installed) ranx."""

import math
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.metrics import clean_ranking, parse_metric, query_metrics  # noqa: E402

M = ["hit@1", "recall@5", "recall@10", "recall@100", "mrr@10", "ndcg@10"]
approx = lambda x: pytest.approx(x, abs=1e-12)  # noqa: E731


def test_single_relevant_at_rank_1():
    r = query_metrics(["d1", "d2", "d3"], {"d1": 1}, M)
    assert r == {m: 1.0 for m in M}


def test_single_relevant_at_rank_3():
    # nDCG = (1/log2(4)) / (1/log2(2)) = 0.5 ; MRR = 1/3
    r = query_metrics(["x", "y", "d1"], {"d1": 1}, M)
    assert r["hit@1"] == 0 and r["recall@5"] == 1 and r["recall@10"] == 1
    assert r["mrr@10"] == approx(1 / 3)
    assert r["ndcg@10"] == approx(0.5)


def test_relevant_between_10_and_100():
    ranking = [f"x{i}" for i in range(10)] + ["d1"]  # rank 11
    r = query_metrics(ranking, {"d1": 1}, M)
    assert r["recall@10"] == 0 and r["mrr@10"] == 0 and r["ndcg@10"] == 0
    assert r["recall@100"] == 1


def test_not_retrieved_and_empty_ranking():
    assert query_metrics(["x"] * 0 + ["a", "b"], {"d1": 1}, M) == {m: 0.0 for m in M}
    assert query_metrics([], {"d1": 1}, M) == {m: 0.0 for m in M}


def test_two_relevant_documents():
    # relevant d1 (rank 1) and d2 (rank 3); d2 also counts for recall@5 only once found
    r = query_metrics(["d1", "x", "d2"], {"d1": 1, "d2": 1}, M + ["recall@1"])
    assert r["recall@1"] == approx(0.5) and r["recall@5"] == 1 and r["hit@1"] == 1
    assert r["mrr@10"] == 1
    # DCG = 1 + 1/log2(4) = 1.5 ; IDCG = 1 + 1/log2(3)
    assert r["ndcg@10"] == approx(1.5 / (1 + 1 / math.log2(3)))


def test_graded_ndcg_linear_gain():
    # ranking b (rel 1), a (rel 2): DCG = 1 + 2/log2(3) ; IDCG = 2 + 1/log2(3)
    r = query_metrics(["b", "a"], {"a": 2, "b": 1}, ["ndcg@10"])
    assert r["ndcg@10"] == approx((1 + 2 / math.log2(3)) / (2 + 1 / math.log2(3)))


def test_non_relevant_judgement_is_ignored():
    r = query_metrics(["n", "d1"], {"d1": 1, "n": 0}, ["hit@1", "mrr@10"])
    assert r == {"hit@1": 0.0, "mrr@10": 0.5}


def test_clean_ranking_and_parse():
    assert clean_ranking(["a", "b", "a", "c", "b"]) == (["a", "b", "c"], 2)
    assert parse_metric("nDCG@10") == ("ndcg", 10)
    with pytest.raises(ValueError):
        parse_metric("map@10")


def test_agrees_with_ranx_on_random_runs():
    ranx = pytest.importorskip("ranx")
    rng = random.Random(0)
    docs = [f"d{i}" for i in range(60)]
    qrels, run, ours = {}, {}, {m: [] for m in M}
    for q in range(200):
        qid = f"q{q}"
        rel = {d: rng.choice([1, 1, 2]) for d in rng.sample(docs, rng.choice([1, 1, 1, 2, 3]))}
        ranking = rng.sample(docs, rng.randint(1, 50))
        qrels[qid] = rel
        run[qid] = {d: float(len(ranking) - i) for i, d in enumerate(ranking)}
        for m, v in query_metrics(ranking, rel, M).items():
            ours[m].append(v)
    names = {"hit@1": "hit_rate@1", "recall@5": "recall@5", "recall@10": "recall@10",
             "recall@100": "recall@100", "mrr@10": "mrr@10", "ndcg@10": "ndcg@10"}
    ref = ranx.evaluate(ranx.Qrels(qrels), ranx.Run(run), list(names.values()), make_comparable=True)
    for m, rname in names.items():
        assert sum(ours[m]) / len(ours[m]) == pytest.approx(ref[rname], abs=1e-9), m
