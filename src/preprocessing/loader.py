"""Read the raw ViHealthQA CSV files without modifying them."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_raw_splits(raw_dir: str | Path, splits: dict, columns: dict) -> tuple[pd.DataFrame, dict]:
    """Return one DataFrame with all splits (in config order) and file metadata.

    Raw ids restart at 1 in every split, so a globally unique
    ``original_id`` = ``"{split}:{raw_id}"`` is created.
    """
    raw_dir = Path(raw_dir)
    frames, files = [], {}
    for split, fname in splits.items():
        path = raw_dir / fname
        df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
        missing = [c for c in columns.values() if c not in df.columns]
        if missing:
            raise ValueError(f"{path}: missing columns {missing}; found {list(df.columns)}")
        out = pd.DataFrame(
            {
                "split": split,
                "row_index": range(len(df)),
                "raw_id": df[columns["id"]].astype(str),
                "question_raw": df[columns["question"]],
                "answer_raw": df[columns["answer"]],
                "link": df[columns["link"]] if "link" in columns else "",
            }
        )
        out["original_id"] = split + ":" + out["raw_id"]
        frames.append(out)
        files[split] = {"file": fname, "rows": len(df), "sha256": sha256_file(path)}
    return pd.concat(frames, ignore_index=True), files
