"""Preprocessing step 3: scan the cleaned data for personal information.

Usage (from the repository root, after scripts/clean_data.py):
    python scripts/pii_scan.py --config configs/rq1.yaml

Detection only – no text is modified. Writes to data/interim/:
    pii_findings.jsonl   one line per finding (masked match/context + character offsets)
    pii_report.json      statistics
    pii_report.md        human-readable report with masked examples
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.loader import sha256_file  # noqa: E402
from src.preprocessing.pii import PIIConfig, PIIDetector  # noqa: E402
from src.preprocessing.utils import load_config, read_jsonl, write_json, write_jsonl, write_text  # noqa: E402

FIELDS = ["question", "answer"]
CATEGORY_ORDER = ["personal_identifier", "quasi_identifier", "professional_name", "organization_contact"]


def build_report(findings: pd.DataFrame, samples: pd.DataFrame, detector: PIIDetector, max_ex: int) -> dict:
    rep: dict = {"n_samples": int(len(samples))}
    types = list(detector.patterns)
    rep["by_type"] = {}
    for t in types:
        sub = findings[findings.type == t]
        rep["by_type"][t] = {
            f: {"occurrences": int((sub.field == f).sum()), "rows": int(sub[sub.field == f].original_id.nunique())}
            for f in FIELDS
        }
        rep["by_type"][t]["categories"] = {k: int(v) for k, v in sub.category.value_counts().items()}
    rep["by_category"] = {}
    for c in CATEGORY_ORDER:
        sub = findings[findings.category == c]
        rep["by_category"][c] = {
            "occurrences": int(len(sub)),
            "samples": int(sub.original_id.nunique()),
            "samples_by_split": {k: int(v) for k, v in sub.drop_duplicates("original_id").split.value_counts().items()},
        }
    sensitive = findings[findings.category == "personal_identifier"]
    rep["samples_with_personal_identifier"] = sorted(sensitive.original_id.unique().tolist())
    rep["types_not_found"] = [t for t in types if not (findings.type == t).any()]
    ex = defaultdict(list)
    for r in findings.itertuples():
        if r.type != "age_mention" and len(ex[r.type]) < max_ex:
            ex[r.type].append({"original_id": r.original_id, "field": r.field, "category": r.category,
                               "masked_match": r.masked_match, "masked_context": r.masked_context})
    rep["examples"] = dict(ex)
    return rep


def render_markdown(rep: dict, meta: dict) -> str:
    esc = lambda s: str(s).replace("|", "\\|")  # noqa: E731
    L = ["# ViHealthQA – Personal information (PII) scan", "",
         f"- Generated: {meta['generated_at']}",
         f"- Input: `{meta['input']}` (sha256 `{meta['input_sha256'][:16]}…`), {rep['n_samples']} samples",
         "- Method: regex heuristics (see `src/preprocessing/pii.py`). Precision and recall were not measured; "
         "absence of a finding does not prove absence of PII.",
         "- **Detection only: no text was modified.** All examples below are masked.", ""]
    L += ["## Findings by type", "", "| Type | Question occ. (rows) | Answer occ. (rows) | Categories |", "|---|---|---|---|"]
    for t, v in rep["by_type"].items():
        cats = ", ".join(f"{k}: {n}" for k, n in v["categories"].items()) or "–"
        L.append(f"| {t} | {v['question']['occurrences']} ({v['question']['rows']}) | {v['answer']['occurrences']} ({v['answer']['rows']}) | {cats} |")
    L += ["", "Not found: " + (", ".join(f"`{t}`" for t in rep["types_not_found"]) or "none"), ""]
    L += ["## Findings by category", "", "| Category | Occurrences | Samples | Samples by split |", "|---|---|---|---|"]
    for c, v in rep["by_category"].items():
        L.append(f"| {c} | {v['occurrences']} | {v['samples']} | {', '.join(f'{k}: {n}' for k, n in v['samples_by_split'].items()) or '–'} |")
    L += ["", "- `personal_identifier`: possible identifiers of askers/patients (names, personal numbers, contacts).",
          "- `quasi_identifier`: birth year, date of birth, age, address fragments – identifying only in combination.",
          "- `professional_name`: named healthcare professionals (public professional role).",
          "- `organization_contact`: hotline numbers of hospitals / organizations.", ""]
    L += [f"Samples with a `personal_identifier` finding: {', '.join(rep['samples_with_personal_identifier']) or 'none'}.", ""]
    L += ["## Masked examples", ""]
    for t, exs in rep["examples"].items():
        L += [f"### {t}", "", "| Sample | Field | Category | Masked context |", "|---|---|---|---|"]
        L += [f"| {e['original_id']} | {e['field']} | {e['category']} | …{esc(e['masked_context'])}… |" for e in exs]
        L.append("")
    L += ["## Policy", "",
          "- The dataset text is kept unchanged so that results stay comparable with published work on ViHealthQA.",
          "- Findings are recorded in `pii_findings.jsonl` (masked, with offsets) for later filtering if required.",
          "- Reports, error analyses and figures must not quote unmasked personal information.", ""]
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--interim-dir", help="override data.interim_dir (input and output)")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    interim = Path(args.interim_dir) if args.interim_dir else ROOT / cfg["data"]["interim_dir"]
    src = interim / "samples_clean.jsonl"
    if not src.exists():
        sys.exit(f"{src} not found – run scripts/clean_data.py first.")

    pcfg = PIIConfig.from_dict(cfg.get("pii"))
    detector = PIIDetector(pcfg)
    samples = pd.DataFrame(read_jsonl(src))
    rows = []
    for s in samples.itertuples():
        for f in FIELDS:
            for hit in detector.detect(getattr(s, f)):
                rows.append({"original_id": s.original_id, "split": s.split, "field": f, **hit})
    cols = ["original_id", "split", "field", "type", "category", "start", "end", "masked_match", "masked_context"]
    findings = pd.DataFrame(rows, columns=cols)

    report = build_report(findings, samples, detector, pcfg.max_examples_per_type)
    meta = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input": str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else str(src),
        "input_sha256": sha256_file(src),
        "pii_config": cfg.get("pii"),
    }
    write_jsonl(findings, interim / "pii_findings.jsonl")
    write_json({"meta": meta, **{k: v for k, v in report.items() if k != "examples"}}, interim / "pii_report.json")
    write_text(render_markdown(report, meta), interim / "pii_report.md")

    summary = {c: v["samples"] for c, v in report["by_category"].items()}
    print(f"findings: {len(findings)} | samples per category: {summary} | outputs -> {interim}")


if __name__ == "__main__":
    main()
