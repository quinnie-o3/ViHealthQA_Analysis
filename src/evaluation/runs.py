"""Run files (per-query retrieval results) and qrels.

Run file = JSON lines, one per query, written by every retriever:

    {"query_id": "q_08023", "doc_ids": ["doc_09584", ...], "scores": [0.91, ...],
     "latency_ms": 12.3, "error": null}

``doc_ids`` are in rank order (rank 1 first). ``error`` is a message if the
retrieval failed; such queries are kept and scored 0.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class QueryResult:
    query_id: str
    doc_ids: list[str] = field(default_factory=list)
    scores: list[float] = field(default_factory=list)
    latency_ms: float | None = None
    error: str | None = None


def write_run(results: list[QueryResult], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in results:
            f.write(json.dumps(asdict(r), ensure_ascii=False) + "\n")


def read_run(path: Path) -> dict[str, QueryResult]:
    run: dict[str, QueryResult] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = QueryResult(**json.loads(line))
                if r.query_id in run:
                    raise ValueError(f"{path}: query {r.query_id} appears twice")
                run[r.query_id] = r
    return run


def read_qrels(path: Path) -> dict[str, dict[str, float]]:
    qrels: dict[str, dict[str, float]] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                qrels.setdefault(r["query_id"], {})[r["doc_id"]] = r["relevance"]
    return qrels


def equivalent_variant_qrels(qrels: dict[str, dict[str, float]], query_metadata: list[dict],
                             classes: list[str]) -> tuple[dict[str, dict[str, float]], int]:
    """Sensitivity-analysis qrels: the original labels plus near-duplicate documents
    of the gold answer whose difference class is in ``classes`` (e.g. only case,
    punctuation or form of address differ). Returns (qrels, number of added labels)."""
    out = {q: dict(d) for q, d in qrels.items()}
    added = 0
    for m in query_metadata:
        q = m["query_id"]
        if q not in out:
            continue
        for nd in m.get("gt_near_duplicate_docs", []):
            if nd["class"] in classes and nd["doc_id"] not in out[q]:
                out[q][nd["doc_id"]] = 1
                added += 1
    return out, added
