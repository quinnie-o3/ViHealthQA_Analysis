"""Preprocessing step 8a: dataset statistics of the processed retrieval files.

Usage (from the repository root, after scripts/validate_data.py):
    python scripts/dataset_stats.py --config configs/rq1.yaml

Writes data/processed/dataset_statistics.json and dataset_statistics.md.
Lengths are measured in characters and in syllables (whitespace-separated
tokens). Model-specific token counts (e.g. E5 sub-words) are measured later
in the retrieval steps.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.utils import load_config, read_jsonl, write_json, write_text  # noqa: E402

PCTS = [25, 50, 75, 90, 95, 99]
WORD = re.compile(r"\w+")


def describe(values) -> dict:
    a = np.asarray(values, dtype=float)
    if a.size == 0:
        return {"n": 0}
    out = {"n": int(a.size), "min": int(a.min()), "mean": round(float(a.mean()), 1), "max": int(a.max())}
    out.update({f"p{p}": round(float(np.percentile(a, p)), 1) for p in PCTS})
    return out


def lengths(texts) -> dict:
    return {"characters": describe([len(t) for t in texts]), "syllables": describe([len(t.split()) for t in texts])}


def overlap(q: str, d: str) -> float:
    """Share of the question's distinct lower-cased syllables that also occur in the answer."""
    qs = set(WORD.findall(q.lower()))
    return len(qs & set(WORD.findall(d.lower()))) / len(qs) if qs else 0.0


def load_report(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    splits = list(cfg["data"]["splits"])
    P, I = ROOT / cfg["data"]["processed_dir"], ROOT / cfg["data"]["interim_dir"]
    corpus = read_jsonl(P / "corpus.jsonl")
    queries = read_jsonl(P / "queries.jsonl")
    qrels = read_jsonl(P / "qrels.jsonl")
    meta = {m["query_id"]: m for m in read_jsonl(P / "query_metadata.jsonl")}
    sources = read_jsonl(P / "doc_sources.jsonl")
    dev_sub = load_report(P / "dev_query_ids.json")
    validation = load_report(P / "validation_report.json")

    doc_text = {d["doc_id"]: d["text"] for d in corpus}
    gold = {r["query_id"]: r["doc_id"] for r in qrels}
    by_split = {s: [q for q in queries if q["split"] == s] for s in splits}

    stats: dict = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    stats["counts"] = {
        "queries": len(queries),
        "queries_by_split": {s: len(by_split[s]) for s in splits},
        "expected_by_split": cfg["data"].get("expected_counts", {}),
        "corpus_documents": len(corpus),
        "qrels": len(qrels),
        "relevant_documents_per_query": dict(Counter(Counter(r["query_id"] for r in qrels).values())),
        "documents_by_origin_splits": dict(Counter("+".join(s["splits"]) for s in sources).most_common()),
        "documents_shared_by_several_queries": sum(len(s["query_ids"]) > 1 for s in sources),
        "dev_subset": {"size": dev_sub.get("size"), "seed": dev_sub.get("seed"), "population": dev_sub.get("population")},
    }
    stats["lengths"] = {
        "questions": {s: lengths([q["text"] for q in by_split[s]]) for s in splits},
        "questions_dev_subset": lengths([q["text"] for q in queries if q["query_id"] in set(dev_sub.get("query_ids", []))]),
        "corpus_documents": lengths(list(doc_text.values())),
        "gold_answers_by_split": {s: lengths([doc_text[gold[q["query_id"]]] for q in by_split[s]]) for s in splits},
    }
    syl = np.array([len(t.split()) for t in doc_text.values()])
    stats["long_documents"] = {f"> {n} syllables": int((syl > n).sum()) for n in (256, 384, 512, 1024)}
    stats["question_answer_overlap"] = {
        "definition": "share of distinct lower-cased question syllables that also occur in the gold answer",
        **{s: describe([round(100 * overlap(q["text"], doc_text[gold[q["query_id"]]])) for q in by_split[s]]) for s in splits},
    }
    vocab = lambda texts: len({w for t in texts for w in WORD.findall(t.lower())})  # noqa: E731
    stats["vocabulary_lowercased_syllables"] = {
        "corpus": vocab(doc_text.values()),
        **{f"questions_{s}": vocab(q["text"] for q in by_split[s]) for s in splits},
    }
    stats["source_sites_by_split"] = {
        s: dict(Counter(meta[q["query_id"]]["link"].split("/")[2].removeprefix("www.") for q in by_split[s]
                        if meta[q["query_id"]].get("link")).most_common()) for s in splits}

    flag = lambda key, fn=bool: {s: sum(fn(meta[q["query_id"]].get(key)) for q in by_split[s]) for s in splits}  # noqa: E731
    stats["documented_data_properties"] = {
        "question_in_other_splits": flag("question_in_other_splits"),
        "pair_in_other_splits": flag("pair_in_other_splits"),
        "answer_in_other_splits": flag("answer_in_other_splits"),
        "question_with_several_distinct_answers": flag("question_n_distinct_answers", lambda v: (v or 0) > 1),
        "gt_has_near_duplicate": flag("gt_near_duplicate_docs"),
        "gt_has_equivalent_variant": flag("gt_has_equivalent_variant"),
        "question_near_duplicate_in_other_splits": flag("question_near_duplicates_other_splits"),
        "answer_contains_question": flag("answer_contains_question"),
        "answer_equals_question": flag("answer_equals_question"),
        "question_pii_other_than_age": flag("question_pii_types", lambda v: bool([t for t in (v or []) if t != "age_mention"])),
    }
    cleaning = load_report(I / "cleaning_report.json")
    stats["preprocessing_summary"] = {
        "cleaning_rules": {r: v["question"]["occurrences"] + v["answer"]["occurrences"] for r, v in cleaning.get("rules", {}).items()},
        "exact_duplicate_answers_merged": load_report(I / "dedup_report.json").get("answers", {}).get("redundant_rows"),
        "near_duplicate_answer_pairs": load_report(I / "near_duplicate_report.json").get("answers", {}).get("pairs_by_class"),
        "pii_samples_by_category": {c: v["samples"] for c, v in load_report(I / "pii_report.json").get("by_category", {}).items()},
        "validation_passed": validation.get("passed"),
        "validation_checks": len(validation.get("checks", [])),
    }

    write_json(stats, P / "dataset_statistics.json")
    write_text(render_markdown(stats, splits), P / "dataset_statistics.md")
    print(f"statistics -> {P / 'dataset_statistics.json'} (validation passed: {validation.get('passed')})")


def render_markdown(st: dict, splits: list[str]) -> str:
    c = st["counts"]
    L = ["# ViHealthQA – Dataset statistics (processed)", "", f"- Generated: {st['generated_at']}",
         f"- Validation passed: {st['preprocessing_summary']['validation_passed']} ({st['preprocessing_summary']['validation_checks']} checks)", "",
         "## Counts", "", "| Split | Queries | Expected | Dev subset |", "|---|---|---|---|"]
    for s in splits:
        L.append(f"| {s} | {c['queries_by_split'][s]} | {c['expected_by_split'].get(s, '–')} | {c['dev_subset']['size'] if s == 'dev' else '–'} |")
    L += [f"| **total** | {c['queries']} | {sum(c['expected_by_split'].values())} | |", "",
          f"Corpus: **{c['corpus_documents']} documents**; qrels: {c['qrels']} (relevant docs per query: {c['relevant_documents_per_query']}); "
          f"documents shared by several queries: {c['documents_shared_by_several_queries']}.", "",
          "Documents by origin splits: " + ", ".join(f"{k}: {v}" for k, v in c["documents_by_origin_splits"].items()), ""]
    L += ["## Lengths (syllables)", "", "| Text | n | mean | p50 | p90 | p95 | p99 | max |", "|---|---|---|---|---|---|---|---|"]
    rows = [(f"questions – {s}", st["lengths"]["questions"][s]["syllables"]) for s in splits]
    rows += [("questions – dev subset", st["lengths"]["questions_dev_subset"]["syllables"]),
             ("corpus documents", st["lengths"]["corpus_documents"]["syllables"])]
    rows += [(f"gold answers – {s}", st["lengths"]["gold_answers_by_split"][s]["syllables"]) for s in splits]
    for name, d in rows:
        L.append(f"| {name} | {d['n']} | {d['mean']} | {d['p50']} | {d['p90']} | {d['p95']} | {d['p99']} | {d['max']} |")
    L += ["", "Long documents: " + ", ".join(f"{k}: {v}" for k, v in st["long_documents"].items()) +
          " (E5 truncates at 512 sub-word tokens; exact counts are measured in the dense step).", ""]
    L += ["## Question–answer lexical overlap (%)", "", st["question_answer_overlap"]["definition"] + ".", "",
          "| Split | mean | p25 | p50 | p75 |", "|---|---|---|---|---|"]
    for s in splits:
        d = st["question_answer_overlap"][s]
        L.append(f"| {s} | {d['mean']} | {d['p25']} | {d['p50']} | {d['p75']} |")
    L += ["", "## Vocabulary (distinct lower-cased syllables)", ""]
    L += [f"- {k}: {v}" for k, v in st["vocabulary_lowercased_syllables"].items()]
    L += ["", "## Source sites", "", "| Split | " + " | ".join(sorted({k for v in st["source_sites_by_split"].values() for k in v})) + " |"]
    sites = sorted({k for v in st["source_sites_by_split"].values() for k in v})
    L.append("|---|" + "---|" * len(sites))
    for s in splits:
        L.append(f"| {s} | " + " | ".join(str(st["source_sites_by_split"][s].get(x, 0)) for x in sites) + " |")
    L += ["", "## Documented data properties (queries per split)", "", "| Property | " + " | ".join(splits) + " |",
          "|---|" + "---|" * len(splits)]
    for k, v in st["documented_data_properties"].items():
        L.append(f"| {k} | " + " | ".join(str(v[s]) for s in splits) + " |")
    ps = st["preprocessing_summary"]
    L += ["", "## Preprocessing summary", "",
          f"- Cleaning rules applied: {ps['cleaning_rules']}",
          f"- Rows whose answer was merged into an existing identical document: {ps['exact_duplicate_answers_merged']}",
          f"- Near-duplicate answer pairs (Jaccard ≥ threshold) by class: {ps['near_duplicate_answer_pairs']}",
          f"- PII scan, samples by category: {ps['pii_samples_by_category']}", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
