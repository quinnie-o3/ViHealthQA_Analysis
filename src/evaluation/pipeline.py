"""Glue shared by the experiment scripts: query sets, qrels variants and the
standard "evaluate a run file and save per-query + summary results" routine."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from src.preprocessing.utils import read_jsonl, write_json

from .evaluate import add_confidence_intervals, evaluate_run, recall_curve
from .latency import summarize_latency
from .runs import equivalent_variant_qrels, read_qrels, read_run

QUERY_SETS = ["smoke", "dev_subset", "dev", "train", "test"]


def query_ids(name: str, processed: Path, cfg: dict, allow_test: bool = False) -> list[str]:
    """Ordered query ids of a named query set. The test split requires allow_test=True."""
    if name == "test" and not allow_test:
        sys.exit("Refusing to use the test split without --final (test must stay isolated during development).")
    if name in ("dev_subset", "smoke"):
        ids = json.loads((processed / "dev_query_ids.json").read_text(encoding="utf-8"))["query_ids"]
        return ids[: cfg["retrieval"]["smoke_queries"]] if name == "smoke" else ids
    return [q["query_id"] for q in read_jsonl(processed / "queries.jsonl") if q["split"] == name]


def load_qrels(kind: str, processed: Path, classes: list[str]) -> dict:
    qrels = read_qrels(processed / "qrels.jsonl")
    if kind == "original":
        return qrels
    return equivalent_variant_qrels(qrels, read_jsonl(processed / "query_metadata.jsonl"), classes)[0]


def evaluate_and_save(run_path: Path, ids: list[str], qrels_kind: str, cfg: dict, processed: Path, out: Path,
                      query_set: str) -> dict:
    ecfg = cfg["evaluation"]
    qrels = load_qrels(qrels_kind, processed, ecfg["sensitivity_equivalent_classes"])
    original = qrels if qrels_kind == "original" else read_qrels(processed / "qrels.jsonl")
    per_q, summary = evaluate_run(read_run(run_path), qrels, ids, ecfg["metrics"])
    add_confidence_intervals(summary, per_q, ecfg["metrics"], ecfg["bootstrap_resamples"],
                             ecfg["confidence_level"], ecfg["seed"])
    summary["recall_curve"] = recall_curve(per_q["first_relevant_rank"], ecfg["recall_curve_k"])
    summary["latency"] = summarize_latency(per_q["latency_ms"].tolist(), ecfg["latency_warmup_queries"])
    summary.update({
        "run": run_path.as_posix(), "queries": query_set, "qrels": qrels_kind,
        "labels_added": sum(len(qrels.get(q, {})) - len(original.get(q, {})) for q in ids),
        "queries_with_added_labels": sum(len(qrels.get(q, {})) > len(original.get(q, {})) for q in ids),
    })
    out.mkdir(parents=True, exist_ok=True)
    per_q.to_csv(out / "per_query.csv", index=False, encoding="utf-8")
    write_json(summary, out / "summary.json")
    return summary


def print_summary(name: str, summary: dict, metrics: list[str]) -> None:
    print(f"{name} on {summary['queries']} ({summary['n_queries_scored']} queries, qrels={summary['qrels']}, "
          f"status={summary['status_counts']})")
    for m in metrics:
        lo, hi = summary["ci"][m]
        print(f"  {m:<11} {summary['metrics'][m]:.4f}  [{lo:.4f}, {hi:.4f}]")
    lat = summary.get("latency", {})
    if lat.get("n"):
        print(f"  latency     mean {lat['mean_ms']} ms | median {lat['median_ms']} | p95 {lat['p95_ms']} (n={lat['n']})")
