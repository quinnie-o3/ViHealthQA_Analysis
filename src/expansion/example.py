"""Read and check the Vietnamese one-shot CSQE example filled in by the partner
(docs/csqe/vi_du_mau_csqe_DIEN_VAO.md) against the candidate file
(docs/csqe/ung_vien_vi_du_mau.json).

Checks (each failure is reported in Vietnamese, nothing is fixed silently):
* the query id is one of the 5 candidates; exactly 4 documents, all from that
  candidate's BM25 top-10, listed in BM25 rank order, gold document included,
  at least one document marked "không liên quan";
* the answer starts with the opening sentence of the prompt file (with the question);
* every "Tài liệu N:" has 1 <= N <= 4, is not a document marked "không liên quan",
  and is followed by key sentences in straight double quotes, one per line;
* every key sentence is copied verbatim from document N (whitespace-normalized).
"""

from __future__ import annotations

import re
from pathlib import Path

_WS = re.compile(r"\s+")


def norm_ws(s: str) -> str:
    return _WS.sub(" ", s).strip()


def _field(md: str, name: str) -> str:
    m = re.search(rf"^{re.escape(name)}\s*:[ \t]*(.*)$", md, flags=re.M)
    return m.group(1).strip() if m else ""


def parse_filled_template(md: str) -> dict:
    """Raw fields of the filled template (no validation)."""
    rows = []
    for line in md.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and cells[0] in {"1", "2", "3", "4"}:
            rows.append({"n": int(cells[0]), "bm25_rank": cells[1], "doc_id": cells[2].strip("`"), "label": cells[3]})
    sec3 = md.split("## 3.", 1)[1] if "## 3." in md else ""
    blocks = re.findall(r"```[^\n]*\n(.*?)```", sec3, flags=re.S)
    return {"author": _field(md, "Người soạn"), "date": _field(md, "Ngày"),
            "candidate": _field(md, "Ứng viên số (1–5)"), "query_id": _field(md, "query_id").strip("`"),
            "reason": _field(md, "Lý do chọn (1–2 câu)"), "rows": rows, "answer": blocks[0] if blocks else ""}


def _label_kind(label: str) -> str | None:
    s = label.lower()
    if "không" in s:
        return "irrelevant"
    if "một phần" in s:
        return "partial"
    if "liên quan" in s:
        return "relevant"
    return None


def build_example(md: str, candidates: list[dict], answer_opening: str, document_label: str = "Tài liệu") -> tuple[dict, list[str]]:
    """Returns (example, errors). The example is usable only if errors is empty."""
    f = parse_filled_template(md)
    errors: list[str] = []
    cand = next((c for c in candidates if c["query_id"] == f["query_id"]), None)
    if cand is None:
        return {}, [f"query_id '{f['query_id']}' không thuộc 5 ứng viên"]

    by_id = {d["doc_id"]: d for d in cand["docs"]}
    rows = sorted(f["rows"], key=lambda r: r["n"])
    if [r["n"] for r in rows] != [1, 2, 3, 4]:
        errors.append(f"bảng tài liệu phải có đúng 4 dòng số 1–4 (đang có {[r['n'] for r in rows]})")
    docs = []
    for r in rows:
        d = by_id.get(r["doc_id"])
        kind = _label_kind(r["label"])
        if d is None:
            errors.append(f"dòng {r['n']}: doc_id '{r['doc_id']}' không nằm trong 10 tài liệu của {cand['query_id']}")
            continue
        if r["bm25_rank"] and r["bm25_rank"] != str(d["rank"]):
            errors.append(f"dòng {r['n']}: hạng BM25 ghi {r['bm25_rank']} nhưng {r['doc_id']} có hạng {d['rank']}")
        if kind is None:
            errors.append(f"dòng {r['n']}: chưa ghi đánh giá (liên quan / liên quan một phần / không liên quan)")
        docs.append({"n": r["n"], "doc_id": d["doc_id"], "bm25_rank": d["rank"], "is_gold": d["is_gold"],
                     "label": kind, "text": d["text"]})
    ranks = [d["bm25_rank"] for d in docs]
    if ranks != sorted(ranks):
        errors.append(f"tài liệu phải theo thứ tự hạng BM25 (đang là {ranks})")
    if docs and not any(d["is_gold"] for d in docs):
        errors.append("thiếu tài liệu ★ (câu trả lời đúng)")
    if docs and not any(d["label"] == "irrelevant" for d in docs):
        errors.append("cần ít nhất 1 tài liệu 'không liên quan'")

    answer = "\n".join(line.rstrip() for line in f["answer"].replace("\r\n", "\n").strip().split("\n"))
    opening = answer_opening.replace("{query}", cand["question"])
    lines = answer.split("\n")
    if not lines or norm_ws(lines[0]) != norm_ws(opening):
        errors.append("câu mở đầu của câu trả lời mẫu không khớp với prompt (kiểm tra câu hỏi và chữ 'truy vấn'/'câu hỏi')")
    sections: dict[int, list[str]] = {}
    current = None
    for i, line in enumerate(lines[1:], start=2):
        s = line.strip()
        if not s:
            continue
        m = re.fullmatch(rf"{re.escape(document_label)}\s+(\d+)\s*:", s)
        if m:
            current = int(m.group(1))
            if current in sections:
                errors.append(f"'{document_label} {current}' xuất hiện hai lần")
            sections[current] = []
            continue
        if current is None:
            errors.append(f"dòng {i} của câu trả lời nằm ngoài mục '{document_label} N:'")
            continue
        q = re.fullmatch(r'"([^"]*)"', s)
        if not q:
            errors.append(f"dòng {i}: câu then chốt phải nằm trọn trong một cặp ngoặc kép thẳng \"...\": {s[:60]}")
            continue
        sections[current].append(q.group(1))
    if not sections:
        errors.append("câu trả lời mẫu chưa có mục 'Tài liệu N:' nào")
    doc_by_n = {d["n"]: d for d in docs}
    for n, sents in sections.items():
        d = doc_by_n.get(n)
        if d is None:
            errors.append(f"'{document_label} {n}': N phải là số thứ tự 1–4 trong ví dụ")
            continue
        if d["label"] == "irrelevant":
            errors.append(f"'{document_label} {n}' được đánh giá 'không liên quan' nên không được trích câu")
        if not sents:
            errors.append(f"'{document_label} {n}' chưa có câu then chốt")
        for s in sents:
            if norm_ws(s) not in norm_ws(d["text"].replace('"', "")):
                errors.append(f"'{document_label} {n}': câu không chép nguyên văn từ tài liệu: \"{s[:60]}...\"")
    for d in docs:
        if d["label"] in ("relevant", "partial") and d["n"] not in sections:
            errors.append(f"tài liệu {d['n']} được đánh giá liên quan nhưng không có mục '{document_label} {d['n']}:'")

    example = {"query_id": cand["query_id"], "original_id": cand.get("original_id"), "question": cand["question"],
               "gold_rank": cand.get("gold_rank"), "docs": docs, "answer": answer,
               "key_sentences": {str(n): s for n, s in sorted(sections.items())},
               "author": f["author"], "date": f["date"], "reason": f["reason"]}
    return example, errors


def load_candidates(path: Path) -> list[dict]:
    import json

    return json.loads(Path(path).read_text(encoding="utf-8"))
