"""Sanity check of the evaluation pipeline on the real data with two trivial runs.

Usage (from the repository root):
    python scripts/make_sanity_runs.py
    python scripts/evaluate_run.py --run outputs/rq1/sanity/oracle_results.jsonl --queries dev_subset
    python scripts/evaluate_run.py --run outputs/rq1/sanity/random_results.jsonl --queries dev_subset

* oracle: the gold document at rank 1, followed by random documents -> every metric must be 1.0
* random: a seeded random permutation of the corpus -> Recall@k ≈ k / |corpus|,
          e.g. Recall@100 ≈ 100 / 9893 ≈ 0.010

These are NOT baselines; they only verify ids, qrels mapping and metric code end-to-end.
Only dev queries are used.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.runs import QueryResult, read_qrels, write_run  # noqa: E402
from src.preprocessing.utils import load_config, read_jsonl  # noqa: E402

DEPTH = 1000


def main() -> None:
    cfg = load_config("configs/rq1.yaml", ROOT)
    processed = ROOT / cfg["data"]["processed_dir"]
    out = ROOT / "outputs" / "rq1" / "sanity"
    docs = [d["doc_id"] for d in read_jsonl(processed / "corpus.jsonl")]
    qrels = read_qrels(processed / "qrels.jsonl")
    dev = [q["query_id"] for q in read_jsonl(processed / "queries.jsonl") if q["split"] == "dev"]
    rng = random.Random(cfg["seed"])

    oracle, rand = [], []
    for q in dev:
        gold = next(iter(qrels[q]))
        perm = rng.sample(docs, DEPTH + 1)
        rest = [d for d in perm if d != gold][: DEPTH - 1]
        oracle.append(QueryResult(q, [gold] + rest, [float(DEPTH - i) for i in range(DEPTH)]))
        ranking = rng.sample(docs, DEPTH)
        rand.append(QueryResult(q, ranking, [float(DEPTH - i) for i in range(DEPTH)]))
    write_run(oracle, out / "oracle_results.jsonl")
    write_run(rand, out / "random_results.jsonl")
    print(f"wrote oracle/random runs for {len(dev)} dev queries -> {out}")


if __name__ == "__main__":
    main()
