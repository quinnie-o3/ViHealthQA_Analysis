"""Run the whole preprocessing pipeline (steps 1-8) in order.

Usage (from the repository root):
    python scripts/prepare_data.py                      # all steps
    python scripts/prepare_data.py --from-step build    # resume from a step

Stops at the first failing step (e.g. a failed validation check).
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STEPS = [
    ("clean", "clean_data.py", "1. load raw CSVs and repair encoding artifacts"),
    ("dedup", "dedup_data.py", "2. exact-duplicate detection, one document per unique answer"),
    ("pii", "pii_scan.py", "3. personal-information scan (report only)"),
    ("near_dup", "near_dup_report.py", "4. near-duplicate report (report only)"),
    ("build", "build_dataset.py", "5. corpus / queries / qrels / metadata"),
    ("dev_subset", "select_dev_subset.py", "7. fixed development subset"),
    ("validate", "validate_data.py", "6. automatic validation"),
    ("stats", "dataset_stats.py", "8a. dataset statistics"),
    ("manifest", "write_manifest.py", "8b. manifest / corpus version"),
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--from-step", choices=[s[0] for s in STEPS], default=STEPS[0][0])
    args = ap.parse_args()

    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    start = [s[0] for s in STEPS].index(args.from_step)
    for key, script, title in STEPS[start:]:
        print(f"\n=== {title} ({script})", flush=True)
        t0 = time.time()
        rc = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--config", args.config], cwd=ROOT, env=env).returncode
        if rc != 0:
            sys.exit(f"\nStep '{key}' failed with exit code {rc}. Fix the problem and resume with --from-step {key}.")
        print(f"--- done in {time.time() - t0:.1f}s", flush=True)
    print("\nPreprocessing finished. See data/processed/dataset_statistics.md and manifest.json.")


if __name__ == "__main__":
    main()
