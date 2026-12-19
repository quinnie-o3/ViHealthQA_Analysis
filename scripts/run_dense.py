"""Baseline 2 – Dense retrieval with multilingual-e5-large (pretrained, no fine-tuning).

Usage (from the repository root; a GPU is strongly recommended, e.g. Colab T4):
    python scripts/run_dense.py --queries smoke          # stage 1
    python scripts/run_dense.py --queries dev_subset     # stage 2
    python scripts/run_dense.py --queries test --final   # stage 3 (frozen configuration only)

Document embeddings are cached in outputs/embeddings/ (reused by later runs and by hybrid retrieval).
Outputs as for BM25: outputs/rq1/<stage>/dense_e5_results.jsonl, _run_meta.json, _eval_*/
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.pipeline import QUERY_SETS, query_ids  # noqa: E402
from src.preprocessing.utils import load_config, read_jsonl  # noqa: E402
from src.retrieval.dense import DenseRetriever  # noqa: E402
from src.retrieval.runner import run_and_evaluate  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--queries", default="smoke", choices=QUERY_SETS)
    ap.add_argument("--final", action="store_true", help="allow the test split (frozen configuration only)")
    ap.add_argument("--batch-size", type=int, help="override dense.batch_size")
    ap.add_argument("--device", help="override dense.device (auto | cuda | cpu)")
    ap.add_argument("--tag", default="", help="suffix for output names")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    dcfg = dict(cfg["dense"])
    if args.batch_size:
        dcfg["batch_size"] = args.batch_size
    if args.device:
        dcfg["device"] = args.device
    processed = ROOT / cfg["data"]["processed_dir"]
    ids = query_ids(args.queries, processed, cfg, args.final)

    corpus = read_jsonl(processed / "corpus.jsonl")
    queries = {q["query_id"]: q["text"] for q in read_jsonl(processed / "queries.jsonl")}
    retriever = DenseRetriever([d["doc_id"] for d in corpus], dcfg["model"], dcfg["revision"], dcfg["max_seq_length"],
                               dcfg["query_prefix"], dcfg["passage_prefix"], dcfg["normalize"], dcfg["batch_size"],
                               dcfg["dtype"], dcfg["device"], dcfg["index"])
    print(f"loading {dcfg['model']} and encoding the corpus (cached after the first run) ...", flush=True)
    retriever.build([d["text"] for d in corpus], cache_dir=ROOT / cfg["dense"]["embedding_cache_dir"])
    print(f"  revision {retriever.revision} | device {retriever.device} | {retriever.stats} | timings {retriever.timings}", flush=True)

    dcfg["revision_resolved"] = retriever.revision
    name = "dense_e5" + (f"_{args.tag}" if args.tag else "")
    run_and_evaluate(retriever, name, "Dense (multilingual-e5-large)", args.queries, ids, queries,
                     min(cfg["retrieval"]["depth"], len(corpus)), cfg, processed, ROOT, dcfg)


if __name__ == "__main__":
    main()
