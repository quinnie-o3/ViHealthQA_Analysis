"""Automatic validation of the processed retrieval files.

Every check returns a result with status ``pass``, ``fail`` or ``info``.
``fail`` means the data must not be used for experiments; ``info`` only
summarises known, documented properties (duplicates, PII, near-duplicates).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .loader import sha256_file
from .normalize import has_invisible, is_nfc, normalize_text

REQUIRED = {
    "corpus": {"doc_id": str, "text": str},
    "queries": {"query_id": str, "text": str, "split": str, "original_id": str},
    "qrels": {"query_id": str, "doc_id": str, "relevance": int},
    "query_metadata": {"query_id": str, "original_id": str, "split": str, "doc_id": str},
    "doc_sources": {"doc_id": str, "query_ids": list, "original_ids": list, "splits": list},
}
DOC_ID = re.compile(r"doc_\d{5}")
QUERY_ID = re.compile(r"q_\d{5}")
MAX_EXAMPLES = 5


@dataclass
class Check:
    name: str
    status: str = "pass"
    detail: str = ""
    violations: int = 0
    examples: list = field(default_factory=list)

    def fail(self, items: list, detail: str) -> "Check":
        if items:
            self.status, self.violations, self.detail = "fail", len(items), detail
            self.examples = [str(x) for x in items[:MAX_EXAMPLES]]
        return self


def _read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def validate(processed: Path, cfg: dict, raw_ids: set[str] | None = None) -> tuple[list[Check], dict]:
    vcfg = cfg.get("validation", {}) or {}
    splits = list(cfg["data"]["splits"])
    expected = cfg["data"].get("expected_counts", {}) or {}
    checks: list[Check] = []

    # ---------------------------------------------------------------- files & schema
    data, missing = {}, []
    for name in REQUIRED:
        p = processed / f"{name}.jsonl"
        if p.exists():
            data[name] = _read(p)
        else:
            missing.append(p.name)
    checks.append(Check("files_exist").fail(missing, "required files are missing"))
    if missing:
        return checks, {}

    bad = []
    for name, fields in REQUIRED.items():
        for i, rec in enumerate(data[name]):
            for f_, typ in fields.items():
                if f_ not in rec or not isinstance(rec[f_], typ) or isinstance(rec[f_], bool):
                    bad.append(f"{name}.jsonl line {i + 1}: field '{f_}' missing or not {typ.__name__}")
    checks.append(Check("schema").fail(bad, "missing fields or wrong types"))

    corpus, queries, qrels = data["corpus"], data["queries"], data["qrels"]
    meta, sources = data["query_metadata"], data["doc_sources"]
    doc_ids = [d["doc_id"] for d in corpus]
    query_ids = [q["query_id"] for q in queries]
    doc_set, query_set = set(doc_ids), set(query_ids)

    # ---------------------------------------------------------------- identifiers
    dup = lambda xs: [k for k, n in Counter(xs).items() if n > 1]  # noqa: E731
    checks.append(Check("unique_doc_ids").fail(dup(doc_ids), "duplicate doc_id"))
    checks.append(Check("unique_query_ids").fail(dup(query_ids), "duplicate query_id"))
    checks.append(Check("unique_original_ids").fail(dup([q["original_id"] for q in queries]), "duplicate original_id"))
    checks.append(Check("id_format").fail(
        [d for d in doc_ids if not DOC_ID.fullmatch(d)] + [q for q in query_ids if not QUERY_ID.fullmatch(q)],
        "ids must look like doc_00001 / q_00001"))
    checks.append(Check("split_values").fail(
        [q["query_id"] for q in queries if q["split"] not in splits or not q["original_id"].startswith(q["split"] + ":")],
        f"split must be one of {splits} and original_id must start with '<split>:'"))
    if raw_ids is not None:
        got = {q["original_id"] for q in queries}
        checks.append(Check("traceable_to_raw").fail(
            sorted(got - raw_ids) + [f"not in queries: {x}" for x in sorted(raw_ids - got)],
            "original_ids must match the raw samples one-to-one"))

    # ---------------------------------------------------------------- texts
    checks.append(Check("no_empty_documents").fail([d["doc_id"] for d in corpus if not d["text"].strip()], "empty document"))
    checks.append(Check("no_empty_queries").fail([q["query_id"] for q in queries if not q["text"].strip()], "empty query"))
    unclean = [r.get("doc_id") or r.get("query_id") for r in corpus + queries
               if not is_nfc(r["text"]) or has_invisible(r["text"]) or normalize_text(r["text"]) != r["text"]]
    checks.append(Check("texts_normalized").fail(unclean, "text not NFC, has invisible chars or irregular whitespace"))
    checks.append(Check("unique_document_texts").fail(dup([d["text"] for d in corpus]), "identical texts must share one doc_id"))
    allowed = set(vcfg.get("allowed_question_in_corpus", []) or [])
    corpus_texts = {d["text"] for d in corpus}
    leaked = [q["original_id"] for q in queries if q["text"] in corpus_texts and q["original_id"] not in allowed]
    checks.append(Check("questions_not_indexed").fail(leaked, "a question appears verbatim as a corpus document"))

    # ---------------------------------------------------------------- relevance labels
    per_query = Counter(r["query_id"] for r in qrels)
    checks.append(Check("one_qrel_per_query").fail(
        [q for q in query_ids if per_query.get(q, 0) != 1], "every query must have exactly one qrel"))
    checks.append(Check("qrels_reference_existing_ids").fail(
        [f"{r['query_id']}->{r['doc_id']}" for r in qrels if r["query_id"] not in query_set or r["doc_id"] not in doc_set],
        "qrel points to an unknown query or document"))
    checks.append(Check("relevance_values").fail(
        [r["query_id"] for r in qrels if r.get("relevance") != 1], "relevance must be 1"))
    used = {r["doc_id"] for r in qrels}
    checks.append(Check("no_orphan_documents").fail(sorted(doc_set - used), "document is not the answer of any query"))

    # ---------------------------------------------------------------- cross-file consistency
    gold = {r["query_id"]: r["doc_id"] for r in qrels}
    checks.append(Check("metadata_consistent").fail(
        [m["query_id"] for m in meta if gold.get(m["query_id"]) != m["doc_id"]]
        + [f"missing metadata: {q}" for q in sorted(query_set - {m["query_id"] for m in meta})],
        "query_metadata must cover every query and agree with qrels"))
    by_doc: dict[str, set] = {}
    for q, d in gold.items():
        by_doc.setdefault(d, set()).add(q)
    checks.append(Check("doc_sources_consistent").fail(
        [s["doc_id"] for s in sources if set(s["query_ids"]) != by_doc.get(s["doc_id"], set())]
        + [f"missing source: {d}" for d in sorted(doc_set - {s['doc_id'] for s in sources})],
        "doc_sources must cover every document and agree with qrels"))

    # ---------------------------------------------------------------- counts & integrity
    counts = Counter(q["split"] for q in queries)
    checks.append(Check("split_counts").fail(
        [f"{s}: {counts.get(s, 0)} != {n}" for s, n in expected.items() if counts.get(s, 0) != n],
        "query counts differ from data.expected_counts"))
    summary_path = processed / "build_summary.json"
    if summary_path.exists():
        recorded = json.loads(summary_path.read_text(encoding="utf-8")).get("outputs_sha256", {})
        changed = [f for f, h in recorded.items() if (processed / f).exists() and sha256_file(processed / f) != h]
        checks.append(Check("unchanged_since_build").fail(changed, "file was modified after build_dataset.py"))
    else:
        checks.append(Check("unchanged_since_build", "fail", "build_summary.json missing", 1))

    # ---------------------------------------------------------------- dev subset (optional file)
    sub_path, scfg = processed / "dev_query_ids.json", cfg.get("dev_subset")
    if scfg and sub_path.exists():
        from .subset import select_subset
        sub = json.loads(sub_path.read_text(encoding="utf-8"))
        ids = sub.get("query_ids", [])
        split_of = {q["query_id"]: q["split"] for q in queries}
        problems = [f"{q} not a {scfg['split']} query" for q in ids if split_of.get(q) != scfg["split"]]
        problems += [f"duplicate {q}" for q in dup(ids)]
        if len(ids) != scfg["size"] or sub.get("seed") != scfg["seed"]:
            problems.append(f"size/seed {len(ids)}/{sub.get('seed')} != config {scfg['size']}/{scfg['seed']}")
        population = [q for q in query_ids if split_of[q] == scfg["split"]]
        if not problems and select_subset(population, scfg["size"], scfg["seed"]) != sorted(ids):
            problems.append("ids differ from a fresh selection with the configured seed")
        checks.append(Check("dev_subset").fail(problems, "dev_query_ids.json inconsistent with queries/config"))

    # ---------------------------------------------------------------- documented properties (info)
    info = {
        "queries_by_split": {s: counts.get(s, 0) for s in splits},
        "documents": len(corpus),
        "allowed_question_in_corpus": sorted(allowed),
        "questions_in_other_splits": Counter(m["split"] for m in meta if m.get("question_in_other_splits")),
        "pairs_in_other_splits": Counter(m["split"] for m in meta if m.get("pair_in_other_splits")),
        "gt_has_near_duplicate": Counter(m["split"] for m in meta if m.get("gt_near_duplicate_docs")),
        "gt_has_equivalent_variant": Counter(m["split"] for m in meta if m.get("gt_has_equivalent_variant")),
        "answer_contains_question": Counter(m["split"] for m in meta if m.get("answer_contains_question")),
        "question_with_pii_other_than_age": Counter(
            m["split"] for m in meta if [t for t in m.get("question_pii_types", []) if t != "age_mention"]),
    }
    info = {k: (dict(v) if isinstance(v, Counter) else v) for k, v in info.items()}
    return checks, info


def render_markdown(checks: list[Check], info: dict, meta: dict) -> str:
    n_fail = sum(c.status == "fail" for c in checks)
    L = ["# ViHealthQA – Validation report", "",
         f"- Generated: {meta['generated_at']}",
         f"- Directory: `{meta['processed_dir']}`",
         f"- Result: **{'PASSED' if n_fail == 0 else f'FAILED ({n_fail} checks)'}** – {len(checks)} checks", "",
         "| Check | Status | Violations | Detail | Examples |", "|---|---|---|---|---|"]
    for c in checks:
        ex = "; ".join(c.examples).replace("|", "\\|")
        L.append(f"| {c.name} | {'✅ pass' if c.status == 'pass' else '❌ fail'} | {c.violations} | {c.detail} | {ex} |")
    L += ["", "## Documented properties (not errors)", ""]
    L += [f"- `{k}`: {v}" for k, v in info.items()]
    L.append("")
    return "\n".join(L)
