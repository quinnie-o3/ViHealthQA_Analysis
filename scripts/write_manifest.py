"""Preprocessing step 8b: manifest identifying the exact data version.

Usage (from the repository root, as the last preprocessing step):
    python scripts/write_manifest.py --config configs/rq1.yaml

Writes data/processed/manifest.json with SHA-256 hashes of the raw files,
the config, the preprocessing code, and all interim/processed files, plus a
short ``corpus_version`` id (derived from corpus, queries and qrels) that every
experiment should record.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as md
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.loader import sha256_file  # noqa: E402
from src.preprocessing.utils import load_config, raw_git_revision, write_json  # noqa: E402

PACKAGES = ["pandas", "numpy", "scipy", "pyyaml", "pytest"]


def hashes(paths, base: Path) -> dict:
    return {p.relative_to(base).as_posix(): sha256_file(p) for p in sorted(paths) if p.is_file()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    raw = ROOT / cfg["data"]["raw_dir"]
    interim, processed = ROOT / cfg["data"]["interim_dir"], ROOT / cfg["data"]["processed_dir"]
    cfg_path = Path(args.config) if Path(args.config).is_absolute() else ROOT / args.config

    proc = hashes([p for p in processed.glob("*") if p.name != "manifest.json"], ROOT)
    core = [proc[f"{cfg['data']['processed_dir']}/{n}.jsonl"] for n in ("corpus", "queries", "qrels")]
    corpus_version = hashlib.sha256("".join(core).encode()).hexdigest()[:12]

    versions = {}
    for pkg in PACKAGES:
        try:
            versions[pkg] = md.version(pkg)
        except md.PackageNotFoundError:
            versions[pkg] = None

    manifest = {
        "dataset": "ViHealthQA",
        "corpus_version": corpus_version,
        "corpus_version_definition": "first 12 hex chars of sha256(sha256(corpus.jsonl) + sha256(queries.jsonl) + sha256(qrels.jsonl))",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "raw": {"source": "https://huggingface.co/datasets/tarudesu/ViHealthQA", "git_revision": raw_git_revision(raw),
                "files": hashes([raw / f for f in cfg["data"]["splits"].values()], ROOT)},
        "config": {cfg_path.relative_to(ROOT).as_posix() if cfg_path.is_relative_to(ROOT) else str(cfg_path): sha256_file(cfg_path)},
        "code": hashes(list((ROOT / "src" / "preprocessing").glob("*.py")) + list((ROOT / "scripts").glob("*.py")), ROOT),
        "interim": hashes(interim.glob("*"), ROOT),
        "processed": proc,
        "environment": {"python": platform.python_version(), "platform": platform.platform(), "packages": versions},
    }
    write_json(manifest, processed / "manifest.json")
    print(f"corpus_version: {corpus_version} -> {processed / 'manifest.json'}")


if __name__ == "__main__":
    main()
