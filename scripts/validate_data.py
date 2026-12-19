"""Preprocessing step 6: validate data/processed before any experiment.

Usage (from the repository root, after scripts/build_dataset.py):
    python scripts/validate_data.py --config configs/rq1.yaml

Writes data/processed/validation_report.{md,json} and exits with code 1 if any
check fails, so it can guard experiment scripts and CI.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.loader import load_raw_splits  # noqa: E402
from src.preprocessing.utils import load_config, write_json, write_text  # noqa: E402
from src.preprocessing.validate import render_markdown, validate  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--processed-dir", help="override data.processed_dir")
    ap.add_argument("--raw-dir", help="override data.raw_dir (used to check traceability)")
    ap.add_argument("--skip-raw", action="store_true", help="do not compare original_ids with the raw files")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    processed = Path(args.processed_dir) if args.processed_dir else ROOT / cfg["data"]["processed_dir"]
    raw_dir = Path(args.raw_dir) if args.raw_dir else ROOT / cfg["data"]["raw_dir"]

    raw_ids = None
    if not args.skip_raw:
        if raw_dir.exists():
            df, _ = load_raw_splits(raw_dir, cfg["data"]["splits"], cfg["data"]["columns"])
            raw_ids = set(df.original_id)
        else:
            print(f"WARNING: {raw_dir} not found – traceability check skipped.")

    checks, info = validate(processed, cfg, raw_ids)
    meta = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "processed_dir": str(processed.relative_to(ROOT)) if processed.is_relative_to(ROOT) else str(processed)}
    failed = [c for c in checks if c.status == "fail"]
    write_json({"meta": meta, "passed": not failed, "checks": [asdict(c) for c in checks], "info": info},
               processed / "validation_report.json")
    write_text(render_markdown(checks, info, meta), processed / "validation_report.md")

    for c in checks:
        mark = "PASS" if c.status == "pass" else "FAIL"
        print(f"[{mark}] {c.name}" + (f" – {c.violations} × {c.detail}; e.g. {c.examples[:3]}" if c.status == "fail" else ""))
    print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed. Report: {processed / 'validation_report.md'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
