"""Preprocessing step 5: write the standardized retrieval files.

Usage (from the repository root, after steps 1-4):
    python scripts/clean_data.py
    python scripts/dedup_data.py
    python scripts/pii_scan.py
    python scripts/near_dup_report.py
    python scripts/build_dataset.py

Reads data/interim/{samples_dedup, answers_unique, pii_findings, near_duplicate_query_flags}.jsonl
and writes to data/processed/:
    corpus.jsonl, queries.jsonl, qrels.jsonl,
    query_metadata.jsonl, doc_sources.jsonl, excluded_rows.jsonl, build_summary.json
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.build import build_files  # noqa: E402
from src.preprocessing.loader import sha256_file  # noqa: E402
from src.preprocessing.utils import load_config, read_jsonl, write_json, write_jsonl  # noqa: E402

INPUTS = {
    "samples": ("samples_dedup.jsonl", "scripts/dedup_data.py"),
    "answers": ("answers_unique.jsonl", "scripts/dedup_data.py"),
    "pii": ("pii_findings.jsonl", "scripts/pii_scan.py"),
    "nd_flags": ("near_duplicate_query_flags.jsonl", "scripts/near_dup_report.py"),
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--interim-dir", help="override data.interim_dir")
    ap.add_argument("--out-dir", help="override data.processed_dir")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    interim = Path(args.interim_dir) if args.interim_dir else ROOT / cfg["data"]["interim_dir"]
    out = Path(args.out_dir) if args.out_dir else ROOT / cfg["data"]["processed_dir"]
    out.mkdir(parents=True, exist_ok=True)

    frames, hashes = {}, {}
    for key, (fname, producer) in INPUTS.items():
        p = interim / fname
        if not p.exists():
            sys.exit(f"{p} not found – run {producer} first.")
        frames[key] = pd.DataFrame(read_jsonl(p))
        hashes[fname] = sha256_file(p)
    if frames["pii"].empty:
        frames["pii"] = pd.DataFrame(columns=["original_id", "field", "type"])

    files = build_files(frames["samples"], frames["answers"], frames["pii"], frames["nd_flags"])
    for name, df in files.items():
        write_jsonl(df, out / f"{name}.jsonl")

    q = files["queries"]
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "inputs_sha256": hashes,
        "counts": {
            "corpus_documents": len(files["corpus"]),
            "queries": len(q),
            "queries_by_split": {k: int(v) for k, v in q.split.value_counts().reindex(list(cfg["data"]["splits"])).items()},
            "qrels": len(files["qrels"]),
            "excluded_rows": len(files["excluded_rows"]),
        },
        "outputs_sha256": {f"{name}.jsonl": sha256_file(out / f"{name}.jsonl") for name in files},
    }
    write_json(summary, out / "build_summary.json")
    c = summary["counts"]
    print(f"corpus: {c['corpus_documents']} docs | queries: {c['queries']} {c['queries_by_split']} | "
          f"qrels: {c['qrels']} | excluded: {c['excluded_rows']} | outputs -> {out}")


if __name__ == "__main__":
    main()
