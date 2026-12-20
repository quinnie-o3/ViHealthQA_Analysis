"""Pack the code needed on Google Colab into one zip file.

Usage (from the repository root):
    python scripts/make_colab_bundle.py          # -> colab/ViHealthQA_code.zip

Upload the zip to /content on Colab (Files panel) and run notebooks/rq1_baselines.ipynb (baselines)
or notebooks/rq1_csqe.ipynb (query expansion). Data are NOT included: the notebook
clones the raw dataset from Hugging Face (pinned revision) and re-runs the
deterministic preprocessing, then checks the corpus_version.
"""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = ["src", "scripts", "configs", "tests", "notebooks", "requirements.txt", "requirements-dense.txt", "requirements-csqe.txt",
           "README.md", "PARTNER_TASK.md"]


def main() -> None:
    out = ROOT / "colab" / "ViHealthQA_code.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    files = []
    for item in INCLUDE:
        p = ROOT / item
        files += [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file() and "__pycache__" not in x.parts)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            info = zipfile.ZipInfo(f.relative_to(ROOT).as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes())
    print(f"{len(files)} files -> {out} ({out.stat().st_size / 1024:.0f} KB)\nsha256 (first 16 chars, compare on Colab): {hashlib.sha256(out.read_bytes()).hexdigest()[:16]}")


if __name__ == "__main__":
    main()
