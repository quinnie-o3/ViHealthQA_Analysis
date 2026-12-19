"""Preprocessing step 4: near-duplicate report (nothing is merged or relabelled).

Usage (from the repository root, after scripts/dedup_data.py):
    python scripts/near_dup_report.py --config configs/rq1.yaml

Reads data/interim/answers_unique.jsonl and samples_dedup.jsonl and writes to data/interim/:
    near_duplicate_answer_pairs.jsonl    document pairs with Jaccard >= threshold
    near_duplicate_question_pairs.jsonl  non-identical question pairs with Jaccard >= threshold
    near_duplicate_query_flags.jsonl     per query: near-duplicates of its ground-truth doc / of its question
    near_duplicate_report.json / .md
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.loader import sha256_file  # noqa: E402
from src.preprocessing.near_dup import (  # noqa: E402
    connected_components, diff_summary, shingle_matrix, similar_pairs, variant_class,
)
from src.preprocessing.utils import load_config, read_jsonl, write_json, write_jsonl, write_text  # noqa: E402

CLASSES = ["case_punct_only", "addressee_only", "other"]
EQUIVALENT = {"case_punct_only", "addressee_only"}


def pair_table(texts, ids, ncfg, skip_identical=False):
    X, sizes = shingle_matrix(texts, ncfg["n"])
    lo = min(ncfg["report_thresholds"] + [ncfg["threshold"]])
    i, j, s = similar_pairs(X, sizes, lo)
    dist = {str(t): int((s >= t).sum()) for t in sorted(ncfg["report_thresholds"])}
    keep = s >= ncfg["threshold"]
    i, j, s = i[keep], j[keep], s[keep]
    words = set(ncfg["addressee_words"])
    rows = []
    for a, b, sc in zip(i.tolist(), j.tolist(), s.tolist()):
        if skip_identical and texts[a] == texts[b]:
            continue
        n_changes, preview = diff_summary(texts[a], texts[b])
        rows.append({"a": ids[a], "b": ids[b], "ia": a, "ib": b, "jaccard": round(sc, 4),
                     "class": variant_class(texts[a], texts[b], words),
                     "n_changed_spans": n_changes, "diff_preview": preview})
    return rows, dist


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--interim-dir", help="override data.interim_dir (input and output)")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    ncfg = cfg["near_duplicates"]
    th = ncfg["threshold"]
    split_order = list(cfg["data"]["splits"].keys())
    interim = Path(args.interim_dir) if args.interim_dir else ROOT / cfg["data"]["interim_dir"]
    ans_path, smp_path = interim / "answers_unique.jsonl", interim / "samples_dedup.jsonl"
    for p in (ans_path, smp_path):
        if not p.exists():
            sys.exit(f"{p} not found – run scripts/dedup_data.py first.")
    answers = read_jsonl(ans_path)
    samples = pd.DataFrame(read_jsonl(smp_path))
    t0 = time.time()

    # ---------------------------------------------------------------- answers
    doc_ids = [a["doc_id"] for a in answers]
    doc_splits = {a["doc_id"]: a["splits"] for a in answers}
    a_rows, a_dist = pair_table([a["text"] for a in answers], doc_ids, ncfg)
    for r in a_rows:
        r["splits_a"], r["splits_b"] = doc_splits[r["a"]], doc_splits[r["b"]]
    clusters = connected_components(len(doc_ids), np.array([r["ia"] for r in a_rows], int), np.array([r["ib"] for r in a_rows], int))
    neigh = defaultdict(list)
    for r in a_rows:
        neigh[r["a"]].append({"doc_id": r["b"], "jaccard": r["jaccard"], "class": r["class"]})
        neigh[r["b"]].append({"doc_id": r["a"], "jaccard": r["jaccard"], "class": r["class"]})

    # -------------------------------------------------------------- questions
    q_ids = samples.query_id.tolist()
    q_split = dict(zip(samples.query_id, samples.split))
    q_oid = dict(zip(samples.query_id, samples.original_id))
    q_rows, q_dist = pair_table(samples.question.tolist(), q_ids, ncfg, skip_identical=True)
    for r in q_rows:
        r["split_a"], r["split_b"] = q_split[r["a"]], q_split[r["b"]]
        r["original_id_a"], r["original_id_b"] = q_oid[r["a"]], q_oid[r["b"]]
    q_neigh = defaultdict(list)
    for r in q_rows:
        q_neigh[r["a"]].append({"query_id": r["b"], "split": r["split_b"], "jaccard": r["jaccard"], "class": r["class"]})
        q_neigh[r["b"]].append({"query_id": r["a"], "split": r["split_a"], "jaccard": r["jaccard"], "class": r["class"]})

    # ------------------------------------------------------------ query flags
    flags = []
    for s in samples.itertuples():
        nd = sorted(neigh.get(s.doc_id, []), key=lambda x: -x["jaccard"]) if isinstance(s.doc_id, str) else []
        qn = sorted((x for x in q_neigh.get(s.query_id, []) if x["split"] != s.split), key=lambda x: -x["jaccard"])
        flags.append({"query_id": s.query_id, "original_id": s.original_id, "split": s.split, "doc_id": s.doc_id,
                      "gt_near_duplicate_docs": nd,
                      "gt_has_equivalent_variant": any(x["class"] in EQUIVALENT for x in nd),
                      "question_near_duplicates_other_splits": qn})
    fl = pd.DataFrame(flags)

    # ----------------------------------------------------------------- report
    rep: dict = {"settings": ncfg}
    rep["answers"] = {
        "documents": len(doc_ids),
        "pairs_by_threshold": a_dist,
        "pairs_at_threshold": len(a_rows),
        "pairs_by_class": {c: sum(r["class"] == c for r in a_rows) for c in CLASSES},
        "documents_involved": len(neigh),
        "clusters": len(clusters),
        "cluster_size_distribution": {str(k): v for k, v in sorted(Counter(len(c) for c in clusters).items())},
        "largest_cluster_size": max((len(c) for c in clusters), default=0),
        "pairs_by_split_combination": dict(Counter(
            "-".join(sorted({x for x in r["splits_a"] + r["splits_b"]}, key=split_order.index)) for r in a_rows).most_common()),
    }
    rep["questions"] = {
        "pairs_by_threshold_incl_identical": q_dist,
        "non_identical_pairs_at_threshold": len(q_rows),
        "pairs_by_class": {c: sum(r["class"] == c for r in q_rows) for c in CLASSES},
        "cross_split_pairs": {f"{a}-{b}": sum({r["split_a"], r["split_b"]} == {a, b} for r in q_rows)
                              for a, b in combinations(split_order, 2)},
    }
    rep["query_impact"] = {}
    for sp_ in split_order:
        sub = fl[fl.split == sp_]
        rep["query_impact"][sp_] = {
            "queries": int(len(sub)),
            "gt_doc_has_near_duplicate": int(sub.gt_near_duplicate_docs.map(bool).sum()),
            "gt_doc_has_equivalent_variant": int(sub.gt_has_equivalent_variant.sum()),
            "question_has_near_duplicate_in_train": int(sub.question_near_duplicates_other_splits.map(
                lambda xs: any(x["split"] == "train" for x in xs)).sum()) if sp_ != "train" else None,
        }
    examples = {}
    for c in CLASSES:
        sel = [r for r in a_rows if r["class"] == c]
        sel = sorted(sel, key=lambda r: -r["jaccard"])
        step = max(1, len(sel) // ncfg["max_examples_per_class"])
        examples[c] = sel[::step][: ncfg["max_examples_per_class"]]
    q_examples = sorted([r for r in q_rows if {"train", "test"} == {r["split_a"], r["split_b"]}], key=lambda r: -r["jaccard"])
    meta = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "inputs": {p.name: sha256_file(p) for p in (ans_path, smp_path)},
        "runtime_seconds": round(time.time() - t0, 1),
    }

    strip = lambda rows: [{k: v for k, v in r.items() if k not in ("ia", "ib")} for r in rows]  # noqa: E731
    write_jsonl(strip(a_rows), interim / "near_duplicate_answer_pairs.jsonl")
    write_jsonl(strip(q_rows), interim / "near_duplicate_question_pairs.jsonl")
    write_jsonl(flags, interim / "near_duplicate_query_flags.jsonl")
    write_json({"meta": meta, **rep, "largest_clusters": [[doc_ids[i] for i in c] for c in clusters[:10]]},
               interim / "near_duplicate_report.json")
    write_text(render_markdown(rep, meta, examples, q_examples, th, ncfg), interim / "near_duplicate_report.md")
    print(f"answer pairs >= {th}: {len(a_rows)} {rep['answers']['pairs_by_class']} | "
          f"question pairs >= {th} (non-identical): {len(q_rows)} | {meta['runtime_seconds']}s | outputs -> {interim}")


def render_markdown(rep, meta, examples, q_examples, th, ncfg) -> str:
    esc = lambda s: str(s).replace("|", "\\|")  # noqa: E731
    a, q = rep["answers"], rep["questions"]
    L = ["# ViHealthQA – Near-duplicate report", "",
         f"- Generated: {meta['generated_at']} (runtime {meta['runtime_seconds']} s)",
         f"- Similarity: exact Jaccard over character {ncfg['n']}-grams of lower-cased text, all pairs (no approximation).",
         f"- Threshold for pair lists and flags: **{th}**.",
         "- **Report only:** no document is merged and no relevance label is added.", "",
         "Classes: `case_punct_only` = identical after lower-casing and removing punctuation/spaces; "
         "`addressee_only` = identical after also collapsing forms of address (anh, chị, bạn, em …); "
         "`other` = any other difference – not shown to be equivalent (ranges from a dropped word to a different medical fact, "
         "e.g. a different allergen or disease in a templated answer). A high Jaccard score does not imply the same medical content.", ""]
    L += ["## Answers (corpus documents)", "", "| Jaccard ≥ | Pairs |", "|---|---|"]
    L += [f"| {t} | {n} |" for t, n in a["pairs_by_threshold"].items()]
    L += ["", f"At {th}: **{a['pairs_at_threshold']} pairs** involving {a['documents_involved']} of {a['documents']} documents, "
          f"forming {a['clusters']} clusters (largest: {a['largest_cluster_size']} documents).", "",
          "| Class | Pairs |", "|---|---|"]
    L += [f"| {c} | {n} |" for c, n in a["pairs_by_class"].items()]
    L += ["", "Cluster sizes: " + ", ".join(f"{k} docs ×{v}" for k, v in a["cluster_size_distribution"].items()), "",
          "Pairs by splits of the two documents: " + ", ".join(f"{k}: {v}" for k, v in a["pairs_by_split_combination"].items()), ""]
    L += ["## Impact on queries", "",
          "| Split | Queries | Ground-truth doc has a near-duplicate | … of class case/addressee only | Question has a near-duplicate in train |",
          "|---|---|---|---|---|"]
    for s, v in rep["query_impact"].items():
        qd = "–" if v["question_has_near_duplicate_in_train"] is None else v["question_has_near_duplicate_in_train"]
        L.append(f"| {s} | {v['queries']} | {v['gt_doc_has_near_duplicate']} | {v['gt_doc_has_equivalent_variant']} | {qd} |")
    L += ["", "For these queries a retriever may rank a near-identical answer above the labelled one and be scored as a miss. "
          "Flags are stored in `near_duplicate_query_flags.jsonl` for sensitivity analyses.", ""]
    L += ["## Questions", "", f"Non-identical question pairs with Jaccard ≥ {th}: {q['non_identical_pairs_at_threshold']} "
          f"({', '.join(f'{c}: {n}' for c, n in q['pairs_by_class'].items())}).", "",
          "Cross-split pairs: " + ", ".join(f"{k}: {v}" for k, v in q["cross_split_pairs"].items()), ""]
    L += ["## Examples – answers", ""]
    for c, rows in examples.items():
        L += [f"### {c}", "", "| Doc A | Doc B | Jaccard | Changed spans | Differences (A → B) |", "|---|---|---|---|---|"]
        L += [f"| {r['a']} ({','.join(r['splits_a'])}) | {r['b']} ({','.join(r['splits_b'])}) | {r['jaccard']:.3f} | {r['n_changed_spans']} | {esc(r['diff_preview'])} |" for r in rows]
        L.append("")
    L += ["## Examples – train/test question pairs", "", "| Query A | Query B | Jaccard | Class | Differences (A → B) |", "|---|---|---|---|---|"]
    L += [f"| {r['original_id_a']} | {r['original_id_b']} | {r['jaccard']:.3f} | {r['class']} | {esc(r['diff_preview'])} |" for r in q_examples[:15]]
    L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    main()
