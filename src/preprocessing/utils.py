"""Small I/O helpers shared by the preprocessing scripts."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import yaml


def load_config(path: str | Path, root: Path) -> dict:
    p = Path(path)
    p = p if p.is_absolute() else root / p
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _default(o):
    return o.item() if hasattr(o, "item") else str(o)


def write_jsonl(records, path: Path) -> None:
    if isinstance(records, pd.DataFrame):
        records = records.to_dict(orient="records")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False, default=_default) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_json(obj, path: Path) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=_default)


def write_text(text: str, path: Path) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def raw_git_revision(raw_dir: Path) -> str | None:
    """Commit hash of the Hugging Face git clone in data/raw, if present."""
    git = raw_dir / ".git"
    try:
        ref = (git / "HEAD").read_text().strip()
        if ref.startswith("ref: "):
            return (git / ref[5:]).read_text().strip()
        return ref
    except OSError:
        main = git / "refs" / "heads" / "main"
        return main.read_text().strip() if main.exists() else None
