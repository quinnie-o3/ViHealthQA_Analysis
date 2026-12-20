"""Build the one-shot CSQE example (configs/csqe_example_vi.json) from the template filled in by the partner.

Usage (from the repository root, after receiving the filled file):
    python scripts/build_csqe_example.py
    python scripts/build_csqe_example.py --filled docs/csqe/vi_du_mau_csqe_DIEN_VAO.md

Reads the candidates (docs/csqe/ung_vien_vi_du_mau.json: the 10 BM25 documents of each candidate,
already cut to 128 words) and the opening sentence from the prompt file, checks every rule of the
template (see src/expansion/example.py) and prints the example exactly as the LLM will see it.

The output is written with "approved": false. After the team has read the printed example,
set "approved": true in configs/csqe_example_vi.json – scripts/run_csqe.py refuses to run before that.
Nothing is written if a rule is broken.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.expansion.example import build_example, load_candidates  # noqa: E402
from src.expansion.prompts import csqe_messages, load_prompts  # noqa: E402
from src.preprocessing.utils import load_config  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--filled", default="docs/csqe/vi_du_mau_csqe_DIEN_VAO.md")
    ap.add_argument("--candidates", default="docs/csqe/ung_vien_vi_du_mau.json")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    prompts = load_prompts(ROOT / cfg["csqe"]["prompts"], require_approved=False)
    md = (ROOT / args.filled).read_text(encoding="utf-8")
    example, errors = build_example(md, load_candidates(ROOT / args.candidates), prompts.answer_opening,
                                    prompts.document_label)
    if errors:
        print("Ví dụ mẫu CHƯA hợp lệ – không ghi file. Lỗi:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    out = ROOT / cfg["csqe"]["example"]
    example = {"approved": False, "status": "CHƯA DUYỆT – đọc bản in bên dưới rồi đặt approved: true",
               "source": args.filled, "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **example}
    out.write_text(json.dumps(example, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    msgs = csqe_messages(prompts, "<CÂU HỎI CẦN MỞ RỘNG>", ["<tài liệu 1>", "...", "<tài liệu 10>"], example)
    for m in msgs:
        print(f"\n===== {m['role']} =====\n{m['content']}")
    print(f"\n-> {out} (approved: false). Prompt file approved: {prompts.approved}.")


if __name__ == "__main__":
    main()
