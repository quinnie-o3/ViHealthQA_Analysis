"""Preprocessing step 7: fixed random subset of development queries.

Usage (from the repository root, after scripts/build_dataset.py):
    python scripts/select_dev_subset.py --config configs/rq1.yaml

Writes data/processed/dev_query_ids.json. Only query ids of the configured split
are read; no test data is touched.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.loader import sha256_file  # noqa: E402
from src.preprocessing.subset import select_subset  # noqa: E402
from src.preprocessing.utils import load_config, read_jsonl, write_json  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--processed-dir", help="override data.processed_dir")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    scfg = cfg["dev_subset"]
    processed = Path(args.processed_dir) if args.processed_dir else ROOT / cfg["data"]["processed_dir"]
    qpath = processed / "queries.jsonl"
    if not qpath.exists():
        sys.exit(f"{qpath} not found – run scripts/build_dataset.py first.")

    population = [q["query_id"] for q in read_jsonl(qpath) if q["split"] == scfg["split"]]
    chosen = select_subset(population, scfg["size"], scfg["seed"])

    meta_path = processed / "query_metadata.jsonl"
    desc = {}
    if meta_path.exists():
        meta = {m["query_id"]: m for m in read_jsonl(meta_path)}
        sel = [meta[q] for q in chosen]
        desc = {
            "question_in_other_splits": sum(bool(m.get("question_in_other_splits")) for m in sel),
            "pair_in_other_splits": sum(bool(m.get("pair_in_other_splits")) for m in sel),
            "gt_has_near_duplicate": sum(bool(m.get("gt_near_duplicate_docs")) for m in sel),
            "gt_has_equivalent_variant": sum(bool(m.get("gt_has_equivalent_variant")) for m in sel),
            "answer_contains_question": sum(bool(m.get("answer_contains_question")) for m in sel),
            "source_site": dict(Counter(m["link"].split("/")[2].removeprefix("www.") for m in sel if m.get("link"))),
        }

    out = {
        "split": scfg["split"],
        "size": len(chosen),
        "seed": scfg["seed"],
        "population": len(population),
        "method": "smallest sha256(f'{seed}:{query_id}') keys; uniform sample without replacement (src/preprocessing/subset.py)",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "queries_sha256": sha256_file(qpath),
        "subset_flags": desc,
        "query_ids": chosen,
    }
    write_json(out, processed / "dev_query_ids.json")
    print(f"selected {len(chosen)} of {len(population)} {scfg['split']} queries (seed {scfg['seed']}) "
          f"-> {processed / 'dev_query_ids.json'}\nflags in subset: {desc}")


if __name__ == "__main__":
    main()
