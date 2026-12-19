import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.evaluate import compare_methods, evaluate_run, recall_curve  # noqa: E402
from src.evaluation.latency import summarize_latency, timer  # noqa: E402
from src.evaluation.runs import QueryResult, equivalent_variant_qrels, read_run, write_run  # noqa: E402
from src.evaluation.stats import bootstrap_ci, holm, paired_permutation_test  # noqa: E402

M = ["hit@1", "mrr@10"]
QRELS = {"q1": {"d1": 1}, "q2": {"d2": 1}, "q3": {"d3": 1}, "q4": {"d4": 1}, "q5": {}}


def test_failed_missing_and_empty_queries_score_zero_and_are_counted():
    run = {
        "q1": QueryResult("q1", ["d1", "x"], [2, 1], 5.0),
        "q2": QueryResult("q2", [], [], 1.0, error="timeout"),
        "q3": QueryResult("q3", [], [], 1.0),
        "q9": QueryResult("q9", ["d1"], [1], 1.0),          # not requested
    }
    per_q, s = evaluate_run(run, QRELS, ["q1", "q2", "q3", "q4", "q5"], M)
    assert per_q.query_id.tolist() == ["q1", "q2", "q3", "q4"]
    assert per_q.status.tolist() == ["ok", "error", "empty", "missing"]
    assert s["metrics"] == {"hit@1": 0.25, "mrr@10": 0.25}  # averaged over 4 scored queries
    assert s["n_without_relevant_docs"] == 1 and s["extra_queries_in_run"] == 1


def test_duplicates_are_removed_and_counted():
    run = {"q1": QueryResult("q1", ["x", "x", "d1"], [3, 3, 1])}
    per_q, s = evaluate_run(run, QRELS, ["q1"], M)
    assert per_q.first_relevant_rank.tolist() == [2] and s["duplicates_removed"] == 1
    assert s["metrics"]["mrr@10"] == 0.5


def test_run_roundtrip_and_duplicate_query_rejected(tmp_path):
    rs = [QueryResult("q1", ["a", "b"], [0.5, 0.25], 1.5), QueryResult("q2", error="boom")]
    write_run(rs, tmp_path / "r.jsonl")
    back = read_run(tmp_path / "r.jsonl")
    assert back["q1"].doc_ids == ["a", "b"] and back["q2"].error == "boom"
    (tmp_path / "bad.jsonl").write_text(2 * (json.dumps({"query_id": "q1"}) + "\n"), encoding="utf-8")
    with pytest.raises(ValueError):
        read_run(tmp_path / "bad.jsonl")


def test_recall_curve():
    ranks = pd.Series([1, 3, None, 12])
    assert recall_curve(ranks, [1, 5, 20]) == {1: 0.25, 5: 0.5, 20: 0.75}


def test_equivalent_variant_qrels():
    meta = [{"query_id": "q1", "gt_near_duplicate_docs": [{"doc_id": "d7", "class": "addressee_only"},
                                                          {"doc_id": "d8", "class": "other"}]}]
    q, added = equivalent_variant_qrels({"q1": {"d1": 1}}, meta, ["case_punct_only", "addressee_only"])
    assert q == {"q1": {"d1": 1, "d7": 1}} and added == 1


def test_bootstrap_ci_and_permutation_test():
    rng = np.random.default_rng(1)
    x = rng.random(300)
    lo, hi = bootstrap_ci(x, 2000, seed=3)
    assert lo < x.mean() < hi and (lo, hi) == bootstrap_ci(x, 2000, seed=3)
    same = paired_permutation_test(x, x, 2000)
    assert same["p_value"] == 1.0
    better = paired_permutation_test(x + 0.2, x, 2000)
    assert better["p_value"] < 0.001 and better["mean_diff"] == pytest.approx(0.2)
    noise = paired_permutation_test(x, rng.permutation(x), 2000)
    assert noise["p_value"] > 0.05


def test_holm():
    adj = holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adj == {"a": pytest.approx(0.03), "c": pytest.approx(0.06), "b": pytest.approx(0.06)}


def test_compare_methods_requires_same_queries():
    a = pd.DataFrame({"query_id": ["q1", "q2"], "hit@1": [1.0, 0.0]})
    b = pd.DataFrame({"query_id": ["q1", "q2"], "hit@1": [0.0, 0.0]})
    out = compare_methods({"A": a, "B": b}, ["hit@1"], 500, 42)
    assert out.loc[0, "diff_a_minus_b"] == 0.5
    with pytest.raises(ValueError):
        compare_methods({"A": a, "B": b.iloc[::-1]}, ["hit@1"], 500, 42)


def test_latency_helpers():
    with timer() as t:
        time.sleep(0.01)
    assert t() >= 9
    s = summarize_latency([100.0, 1.0, 2.0, 3.0, None], warmup=1)
    assert s["n"] == 3 and s["mean_ms"] == 2.0 and s["median_ms"] == 2.0 and s["warmup_excluded"] == 1
