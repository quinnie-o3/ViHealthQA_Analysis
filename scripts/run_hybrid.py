"""Baseline 3 – Hybrid retrieval: Reciprocal Rank Fusion of BM25 and Dense (E5).

Reuses the component run files of the same stage (no re-indexing, no re-encoding):
    outputs/rq1/<stage>/bm25_results.jsonl  and  outputs/rq1/<stage>/dense_e5_results.jsonl

Usage (from the repository root, after run_bm25.py and run_dense.py on the same query set):
    python scripts/run_hybrid.py --queries smoke
    python scripts/run_hybrid.py --queries dev_subset
    python scripts/run_hybrid.py --queries test --final      # frozen configuration only

Checks before fusing: both components cover every query, were run on the same
corpus_version, and returned at least `hybrid.candidate_depth` candidates (or the
corpus size). Writes hybrid_rrf_results.jsonl, _run_meta.json and _eval_*/.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.latency import hardware_info, summarize_latency  # noqa: E402
from src.evaluation.pipeline import QUERY_SETS, evaluate_and_save, print_summary, query_ids  # noqa: E402
from src.evaluation.runs import read_run, write_run  # noqa: E402
from src.preprocessing.utils import load_config, write_json  # noqa: E402
from src.retrieval.hybrid import fuse_runs  # noqa: E402
from src.retrieval.runner import STAGE_DIR  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--queries", default="smoke", choices=QUERY_SETS)
    ap.add_argument("--final", action="store_true", help="allow the test split (frozen configuration only)")
    ap.add_argument("--rrf-k", type=int, help="override hybrid.rrf_k")
    ap.add_argument("--tag", default="", help="suffix for output names")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    hcfg = dict(cfg["hybrid"])
    if args.rrf_k is not None:
        hcfg["rrf_k"] = args.rrf_k
    processed = ROOT / cfg["data"]["processed_dir"]
    ids = query_ids(args.queries, processed, cfg, args.final)
    stage = ROOT / cfg["retrieval"]["output_dir"] / STAGE_DIR[args.queries]
    n_docs = sum(1 for _ in open(processed / "corpus.jsonl", encoding="utf-8"))
    depth = min(hcfg["candidate_depth"], n_docs)

    runs, metas = {}, {}
    for comp in hcfg["components"]:
        path, meta_path = stage / f"{comp}_results.jsonl", stage / f"{comp}_run_meta.json"
        if not path.exists():
            sys.exit(f"{path} not found – run the {comp} baseline on --queries {args.queries} first.")
        runs[comp] = read_run(path)
        metas[comp] = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        missing = [q for q in ids if q not in runs[comp]]
        if missing:
            sys.exit(f"{comp}: {len(missing)} queries missing (e.g. {missing[:3]}) – rerun it on the same query set.")
        if metas[comp].get("depth", depth) < depth:
            sys.exit(f"{comp} was run with depth {metas[comp].get('depth')} < candidate depth {depth}.")
    versions = {c: m.get("corpus_version") for c, m in metas.items()}
    if len(set(versions.values())) > 1:
        sys.exit(f"components were run on different corpus versions: {versions}")

    t0 = time.perf_counter()
    results = fuse_runs(runs, ids, hcfg["rrf_k"], depth, min(cfg["retrieval"]["depth"], n_docs))
    wall = time.perf_counter() - t0
    name = "hybrid_rrf" + (f"_{args.tag}" if args.tag else "")
    run_path = stage / f"{name}_results.jsonl"
    write_run(results, run_path)

    meta = {
        "method": name, "baseline": "Hybrid (RRF of " + " + ".join(hcfg["components"]) + ")", "query_set": args.queries,
        "n_queries": len(ids), "depth": min(cfg["retrieval"]["depth"], n_docs),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus_version": next(iter(versions.values()), None), "config": hcfg,
        "fusion": {"formula": "sum_m 1/(k + rank_m(d)), one-based ranks, absent = 0, ties by doc_id",
                   "candidate_depth": depth,
                   "latency_definition": "sum of component latencies + fusion time (sequential execution)"},
        "components": {c: {"run": f"{c}_results.jsonl", "generated_at": m.get("generated_at"),
                           "hardware": m.get("hardware"), "latency": m.get("latency")} for c, m in metas.items()},
        "hardware_fusion": hardware_info(), "fusion_wall_time_s": round(wall, 3),
        "latency": summarize_latency([r.latency_ms for r in results], cfg["evaluation"]["latency_warmup_queries"]),
        "failed_queries": [r.query_id for r in results if r.error],
    }
    write_json(meta, stage / f"{name}_run_meta.json")
    summary = evaluate_and_save(run_path, ids, "original", cfg, processed, stage / f"{name}_eval_{args.queries}_original",
                                args.queries)
    print_summary(name, summary, cfg["evaluation"]["metrics"])
    print(f"-> {run_path}")


if __name__ == "__main__":
    main()
