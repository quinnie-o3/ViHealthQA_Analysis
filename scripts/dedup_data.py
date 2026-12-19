"""Preprocessing step 2: detect exact duplicates in the cleaned data.

Usage (from the repository root, after scripts/clean_data.py):
    python scripts/dedup_data.py --config configs/rq1.yaml

Reads data/interim/samples_clean.jsonl and writes to data/interim/:
    samples_dedup.jsonl   one line per sample, with query_id, doc_id, group ids and duplicate flags
    answers_unique.jsonl  one line per unique cleaned answer = future corpus document
    dedup_report.json     machine-readable statistics
    dedup_report.md       human-readable report
"""

from __future__ import annotations

import argparse
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.dedup import build_report, deduplicate, render_markdown  # noqa: E402
from src.preprocessing.loader import sha256_file  # noqa: E402
from src.preprocessing.utils import load_config, read_jsonl, write_json, write_jsonl, write_text  # noqa: E402

SAMPLE_COLUMNS = [
    "query_id", "original_id", "split", "raw_id", "question", "doc_id",
    "question_group", "pair_group",
    "answer_count", "question_count", "pair_count", "question_n_distinct_answers",
    "answer_dup_within_split", "question_dup_within_split", "pair_dup_within_split",
    "answer_in_other_splits", "question_in_other_splits", "pair_in_other_splits",
    "question_empty", "answer_empty", "link",
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--interim-dir", help="override data.interim_dir (input and output)")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    dcfg = cfg["data"]
    interim = Path(args.interim_dir) if args.interim_dir else ROOT / dcfg["interim_dir"]
    src = interim / "samples_clean.jsonl"
    if not src.exists():
        sys.exit(f"{src} not found – run scripts/clean_data.py first.")
    split_order = list(dcfg["splits"].keys())

    df = pd.DataFrame(read_jsonl(src))
    df["raw_id"] = df["raw_id"].astype(str)
    samples, answers = deduplicate(df, split_order)
    report = build_report(samples, answers, split_order)
    meta = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input": str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else str(src),
        "input_sha256": sha256_file(src),
        "duplicate_definition": "exact string match of cleaned text",
        "python": platform.python_version(),
        "pandas": pd.__version__,
    }

    write_jsonl(samples[SAMPLE_COLUMNS], interim / "samples_dedup.jsonl")
    write_jsonl(answers, interim / "answers_unique.jsonl")
    write_json({"meta": meta, **report}, interim / "dedup_report.json")
    write_text(render_markdown(report, meta), interim / "dedup_report.md")

    a = report["answers"]
    print(f"samples: {report['counts']['total']} | unique answers (documents): {a['unique']} "
          f"| redundant answer rows: {a['redundant_rows']} | outputs -> {interim}")


if __name__ == "__main__":
    main()
