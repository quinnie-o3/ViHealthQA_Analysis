"""Chat messages of KEQE and CSQE, built exactly like the official code:

KEQE   [system: keqe.system, user: keqe.user(query)]
CSQE   [system: csqe.system,
        user: csqe.user(example query, example documents),   <- one-shot example
        assistant: example answer,
        user: csqe.user(query, top-10 BM25 documents)]

Templates come from configs/csqe_prompts_vi.yaml; the one-shot example from
configs/csqe_example_vi.json (built by scripts/build_csqe_example.py from the
partner's filled template). Placeholders are replaced literally, so braces in a
question cannot break the template.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import yaml


class NotApprovedError(RuntimeError):
    """Raised when a prompt file or the one-shot example has not been approved by the team."""


@dataclass
class PromptSet:
    keqe_system: str
    keqe_user: str
    csqe_system: str
    csqe_user: str
    answer_opening: str
    document_label: str
    approved: bool
    source: str = ""

    def sha(self) -> str:
        payload = json.dumps([self.keqe_system, self.keqe_user, self.csqe_system, self.csqe_user], ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()[:12]


def load_prompts(path: Path, require_approved: bool = True) -> PromptSet:
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    ps = PromptSet(cfg["keqe"]["system"], cfg["keqe"]["user"], cfg["csqe"]["system"], cfg["csqe"]["user"],
                   cfg["csqe"]["answer_opening"], cfg["csqe"]["document_label"], bool(cfg.get("approved")), str(path))
    if require_approved and not ps.approved:
        raise NotApprovedError(f"{path}: prompt chưa được duyệt (approved: false). Duyệt bản dịch rồi đặt approved: true.")
    return ps


def load_example(path: Path, require_approved: bool = True) -> dict:
    path = Path(path)
    if not path.exists():
        raise NotApprovedError(f"{path} chưa có: chạy scripts/build_csqe_example.py trên file ví dụ partner đã điền.")
    ex = json.loads(path.read_text(encoding="utf-8"))
    if require_approved and not ex.get("approved"):
        raise NotApprovedError(f"{path}: ví dụ mẫu chưa được duyệt (approved: false).")
    return ex


def format_documents(docs: list[str]) -> str:
    return "\n".join(f"{i}. {d}" for i, d in enumerate(docs, start=1))


def fill(template: str, **values: str) -> str:
    out = template
    for k, v in values.items():
        out = out.replace("{" + k + "}", v)
    return out


def keqe_messages(p: PromptSet, query: str) -> list[dict]:
    return [{"role": "system", "content": p.keqe_system},
            {"role": "user", "content": fill(p.keqe_user, query=query)}]


def csqe_messages(p: PromptSet, query: str, docs: list[str], example: dict) -> list[dict]:
    ex_docs = [d["text"] for d in example["docs"]]
    return [{"role": "system", "content": p.csqe_system},
            {"role": "user", "content": fill(p.csqe_user, query=example["question"], documents=format_documents(ex_docs))},
            {"role": "assistant", "content": example["answer"]},
            {"role": "user", "content": fill(p.csqe_user, query=query, documents=format_documents(docs))}]
