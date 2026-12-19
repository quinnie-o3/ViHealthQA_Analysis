"""Evaluate one run file with the shared evaluation framework.

Usage (from the repository root):
    python scripts/evaluate_run.py --run outputs/rq1/dev/bm25_results.jsonl --queries dev_subset
    python scripts/evaluate_run.py --run ... --queries dev_subset --qrels equivalent   # sensitivity analysis
    python scripts/evaluate_run.py --run ... --queries test --final                   # final evaluation only

Query sets: smoke (first N dev-subset queries), dev_subset (300 fixed dev queries), dev, train, test.
Evaluating on the test split requires --final, to keep the test set isolated during development.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.pipeline import QUERY_SETS, evaluate_and_save, print_summary, query_ids  # noqa: E402
from src.preprocessing.utils import load_config  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--run", required=True, type=Path)
    ap.add_argument("--queries", default="dev_subset", choices=QUERY_SETS)
    ap.add_argument("--qrels", default="original", choices=["original", "equivalent"])
    ap.add_argument("--final", action="store_true", help="allow evaluation on the test split")
    ap.add_argument("--out", type=Path, help="output directory (default: <run>_eval_<queries>_<qrels>/)")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    processed = ROOT / cfg["data"]["processed_dir"]
    ids = query_ids(args.queries, processed, cfg, args.final)
    out = args.out or args.run.with_name(f"{args.run.stem}_eval_{args.queries}_{args.qrels}")
    summary = evaluate_and_save(args.run, ids, args.qrels, cfg, processed, out, args.queries)
    print_summary(args.run.name, summary, cfg["evaluation"]["metrics"])
    print(f"-> {out}")


if __name__ == "__main__":
    main()
