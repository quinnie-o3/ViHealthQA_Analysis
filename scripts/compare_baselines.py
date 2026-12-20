"""Compare the evaluated baselines of one stage (same queries, same qrels).

Usage (from the repository root):
    python scripts/compare_baselines.py --queries dev_subset
    python scripts/compare_baselines.py --queries test --final
    python scripts/compare_baselines.py --queries dev_subset --tag csqe_s1 \
        --methods bm25 dense_e5 hybrid_rrf bm25_keqe_s1 bm25_csqe_s1 e5_csqe_s1

Reads outputs/rq1/<stage>/<method>_eval_<queries>_original/{per_query.csv,summary.json}
for every method in `comparison.methods` (or --methods) that is present, and writes to outputs/rq1/<stage>/:
    baseline_metrics.csv     one row per method: metrics, 95% CIs, latency (mean / median / p95 ms)
    significance_tests.csv   paired permutation tests for every pair and metric (Holm-adjusted per metric)
    comparison.md            the table in the RQ1 report format
With --tag T the files are named baseline_metrics_T.csv, significance_tests_T.csv, comparison_T.md
(the baseline files are not overwritten).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.evaluate import compare_methods  # noqa: E402
from src.evaluation.pipeline import QUERY_SETS  # noqa: E402
from src.preprocessing.utils import load_config, write_text  # noqa: E402
from src.retrieval.runner import STAGE_DIR  # noqa: E402

LABELS = {"bm25": "BM25", "dense_e5": "Dense (E5)", "hybrid_rrf": "Hybrid (RRF)"}
EXPANSION_LABELS = {"bm25_keqe": "BM25+KEQE", "bm25_csqe": "BM25+CSQE", "e5_csqe": "E5+CSQE"}


def label(method: str) -> str:
    if method in LABELS:
        return LABELS[method]
    for prefix, name in EXPANSION_LABELS.items():
        if method.startswith(prefix + "_s"):
            return f"{name} (seed {method[len(prefix) + 2:]})"
    return method
HEAD = {"hit@1": "Hit@1", "recall@5": "R@5", "recall@10": "R@10", "recall@100": "R@100", "mrr@10": "MRR@10", "ndcg@10": "nDCG@10"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--queries", default="dev_subset", choices=QUERY_SETS)
    ap.add_argument("--final", action="store_true", help="required for the test split")
    ap.add_argument("--methods", nargs="+", help="override comparison.methods (run names)")
    ap.add_argument("--tag", default="", help="suffix of the output files")
    args = ap.parse_args()
    if args.queries == "test" and not args.final:
        sys.exit("Refusing to compare on the test split without --final.")

    cfg = load_config(args.config, ROOT)
    metrics, ecfg = cfg["evaluation"]["metrics"], cfg["evaluation"]
    stage = ROOT / cfg["retrieval"]["output_dir"] / STAGE_DIR[args.queries]
    per_query, rows = {}, []
    suffix = f"_{args.tag}" if args.tag else ""
    for m in args.methods or cfg["comparison"]["methods"]:
        ev = stage / f"{m}_eval_{args.queries}_original"
        if not (ev / "per_query.csv").exists():
            print(f"skip {m}: {ev} not found")
            continue
        per_query[m] = pd.read_csv(ev / "per_query.csv")
        s = json.loads((ev / "summary.json").read_text(encoding="utf-8"))
        meta_p = stage / f"{m}_run_meta.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
        row = {"method": label(m), "n_queries": s["n_queries_scored"], "status": s["status_counts"],
               "corpus_version": meta.get("corpus_version")}
        for k in metrics:
            row[k] = s["metrics"][k]
            row[f"{k}_ci_low"], row[f"{k}_ci_high"] = s["ci"][k]
        lat = s.get("latency", {})
        row.update({"latency_mean_ms": lat.get("mean_ms"), "latency_median_ms": lat.get("median_ms"),
                    "latency_p95_ms": lat.get("p95_ms")})
        rows.append(row)
    if not rows:
        sys.exit("no evaluated method found")
    versions = {r["corpus_version"] for r in rows if r["corpus_version"]}
    if len(versions) > 1:
        sys.exit(f"methods were run on different corpus versions: {versions}")

    table = pd.DataFrame(rows)
    table.to_csv(stage / f"baseline_metrics{suffix}.csv", index=False)
    sig = compare_methods(per_query, metrics, ecfg["permutation_resamples"], ecfg["seed"]) if len(per_query) > 1 else pd.DataFrame()
    if len(sig):
        sig["method_a"], sig["method_b"] = sig["method_a"].map(label), sig["method_b"].map(label)
        sig.to_csv(stage / f"significance_tests{suffix}.csv", index=False)

    L = [f"# RQ1 – Baseline comparison ({args.queries}, {rows[0]['n_queries']} queries)", "",
         f"corpus_version: `{next(iter(versions), 'unknown')}`. Metrics are means over queries; 95% bootstrap CIs in brackets.", "",
         "| Method | " + " | ".join(HEAD[k] for k in metrics) + " | Latency (ms) |",
         "|---|" + "---|" * (len(metrics) + 1)]
    for r in rows:
        cells = [f"{r[k]:.4f} [{r[f'{k}_ci_low']:.3f}, {r[f'{k}_ci_high']:.3f}]" for k in metrics]
        L.append(f"| {r['method']} | " + " | ".join(cells) + f" | {r['latency_mean_ms']} (median {r['latency_median_ms']}, p95 {r['latency_p95_ms']}) |")
    if len(sig):
        L += ["", "## Paired permutation tests (Holm-adjusted per metric)", "", "| Metric | A | B | mean A − B | p | p (Holm) |",
              "|---|---|---|---|---|---|"]
        L += [f"| {HEAD[r.metric]} | {r.method_a} | {r.method_b} | {r.diff_a_minus_b:+.4f} | {r.p_value:.4f} | {r.p_holm:.4f} |"
              for r in sig.itertuples()]
    L += ["", "Latency: end-to-end per query, one query at a time, first queries excluded as warm-up. "
          "Methods measured on different hardware are not directly comparable – see each *_run_meta.json.", ""]
    write_text("\n".join(L), stage / f"comparison{suffix}.md")
    print("\n".join(L))


if __name__ == "__main__":
    main()
