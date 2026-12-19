"""Shared experiment loop for every retriever, so that all baselines are run,
timed, saved and evaluated in exactly the same way.

A retriever only needs:
    search(query_id, text, k) -> QueryResult   (end-to-end, timed inside)
    describe() -> dict                         (configuration, versions, timings)
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from src.evaluation.latency import hardware_info, summarize_latency
from src.evaluation.pipeline import evaluate_and_save, print_summary
from src.evaluation.runs import write_run
from src.preprocessing.utils import write_json

STAGE_DIR = {"smoke": "smoke", "dev_subset": "dev", "dev": "dev_full", "train": "train", "test": "test"}


def run_and_evaluate(retriever, name: str, baseline: str, query_set: str, ids: list[str], queries: dict[str, str],
                     depth: int, cfg: dict, processed: Path, root: Path, config_used: dict) -> dict:
    out_dir = root / cfg["retrieval"]["output_dir"] / STAGE_DIR[query_set]
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    results = []
    for i, q in enumerate(ids, start=1):
        results.append(retriever.search(q, queries[q], depth))
        if i % 100 == 0 or i == len(ids):
            print(f"  retrieved {i}/{len(ids)}", flush=True)
    wall = time.perf_counter() - t0
    run_path = out_dir / f"{name}_results.jsonl"
    write_run(results, run_path)

    manifest = processed / "manifest.json"
    meta = {
        "method": name, "baseline": baseline, "query_set": query_set, "n_queries": len(ids), "depth": depth,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus_version": json.loads(manifest.read_text(encoding="utf-8"))["corpus_version"] if manifest.exists() else None,
        "config": config_used, "retriever": retriever.describe(), "hardware": hardware_info(),
        "retrieval_wall_time_s": round(wall, 3),
        "latency": summarize_latency([r.latency_ms for r in results], cfg["evaluation"]["latency_warmup_queries"]),
        "failed_queries": [r.query_id for r in results if r.error],
    }
    write_json(meta, out_dir / f"{name}_run_meta.json")

    summary = evaluate_and_save(run_path, ids, "original", cfg, processed,
                                out_dir / f"{name}_eval_{query_set}_original", query_set)
    print_summary(name, summary, cfg["evaluation"]["metrics"])
    print(f"-> {run_path}")
    return summary
