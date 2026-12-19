"""Baseline 1 – BM25 sparse retrieval.

Usage (from the repository root):
    python scripts/run_bm25.py --queries smoke                 # stage 1: a few dev queries
    python scripts/run_bm25.py --queries dev_subset            # stage 2: 300 fixed dev queries
    python scripts/run_bm25.py --queries dev_subset --method robertson --tag robertson
    python scripts/run_bm25.py --queries test --final          # stage 3: only with the frozen configuration

Writes to outputs/rq1/<stage>/:
    <name>_results.jsonl    ranked doc ids + scores + latency per query (depth = retrieval.depth)
    <name>_run_meta.json    configuration, versions, hardware, corpus version, timings
    <name>_eval_<queries>_original/   per-query metrics and summary (with 95% CIs)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.pipeline import QUERY_SETS, query_ids  # noqa: E402
from src.preprocessing.utils import load_config, read_jsonl  # noqa: E402
from src.retrieval.bm25 import BM25Retriever  # noqa: E402
from src.retrieval.runner import run_and_evaluate  # noqa: E402
from src.retrieval.tokenize import VietnameseTokenizer  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--queries", default="smoke", choices=QUERY_SETS)
    ap.add_argument("--final", action="store_true", help="allow the test split (frozen configuration only)")
    ap.add_argument("--method", help="override bm25.method (lucene | robertson)")
    ap.add_argument("--k1", type=float, help="override bm25.k1")
    ap.add_argument("--b", type=float, help="override bm25.b")
    ap.add_argument("--tag", default="", help="suffix for output names, e.g. robertson")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    bcfg = dict(cfg["bm25"])
    for key in ("method", "k1", "b"):
        if getattr(args, key) is not None:
            bcfg[key] = getattr(args, key)
    processed = ROOT / cfg["data"]["processed_dir"]
    ids = query_ids(args.queries, processed, cfg, args.final)

    corpus = read_jsonl(processed / "corpus.jsonl")
    queries = {q["query_id"]: q["text"] for q in read_jsonl(processed / "queries.jsonl")}
    tokenizer = VietnameseTokenizer(bcfg["tokenizer"], bcfg["lowercase"], bcfg["drop_punctuation"])
    retriever = BM25Retriever([d["doc_id"] for d in corpus], tokenizer, bcfg["k1"], bcfg["b"], bcfg["method"])
    print(f"building BM25 index ({bcfg['method']}, k1={bcfg['k1']}, b={bcfg['b']}, tokenizer={bcfg['tokenizer']}) ...", flush=True)
    retriever.build([d["text"] for d in corpus], cache_dir=ROOT / cfg["retrieval"]["cache_dir"] / "bm25")
    print(f"  {retriever.stats} | timings {retriever.timings}", flush=True)

    name = "bm25" + (f"_{args.tag}" if args.tag else "")
    run_and_evaluate(retriever, name, "BM25", args.queries, ids, queries, min(cfg["retrieval"]["depth"], len(corpus)),
                     cfg, processed, ROOT, bcfg)


if __name__ == "__main__":
    main()
