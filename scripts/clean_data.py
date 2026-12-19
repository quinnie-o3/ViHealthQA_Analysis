"""Preprocessing step 1: load raw CSVs and repair encoding artifacts.

Usage (from the repository root):
    python scripts/clean_data.py --config configs/rq1.yaml

Reads data/raw/*.csv (never modified) and writes to data/interim/:
    samples_clean.jsonl     one line per raw sample with cleaned question/answer
    cleaning_events.jsonl   every individual change (rule, match, replacement, context)
    cleaning_report.json    statistics
    cleaning_report.md      human-readable report
"""

from __future__ import annotations

import argparse
import platform
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.clean import CleaningConfig, TextCleaner  # noqa: E402
from src.preprocessing.loader import load_raw_splits  # noqa: E402
from src.preprocessing.normalize import has_invisible, is_nfc, normalize_text  # noqa: E402
from src.preprocessing.utils import (  # noqa: E402
    load_config, raw_git_revision, write_json, write_jsonl, write_text,
)

FIELDS = ["question", "answer"]
RULES = ["html_unescape", "char_map", "orphan_combining_mark", "glued_sentence_split", "glued_sentence_skipped_exception"]


def build_report(df: pd.DataFrame, events: list[dict]) -> dict:
    rep: dict = {}
    rep["raw_text_issues"] = {
        f: {
            "not_nfc": int((~df[f"{f}_raw"].map(is_nfc)).sum()),
            "has_invisible_chars": int(df[f"{f}_raw"].map(has_invisible).sum()),
            "has_nbsp_or_special_space": int(df[f"{f}_raw"].str.contains("[\u00a0\u2000-\u200a\u202f\u205f\u3000]").sum()),
            "changed_by_normalization": int((df[f"{f}_raw"].map(normalize_text) != df[f"{f}_raw"].str.strip()).sum()),
        }
        for f in FIELDS
    }
    ev = pd.DataFrame(events) if events else pd.DataFrame(columns=["original_id", "field", "rule", "match", "replacement", "context"])
    rep["rules"] = {}
    for rule in RULES:
        sub = ev[ev.rule == rule]
        rep["rules"][rule] = {
            f: {"occurrences": int((sub.field == f).sum()), "rows": int(sub[sub.field == f].original_id.nunique())}
            for f in FIELDS
        }
    rep["char_map_breakdown"] = {
        f"{m} -> {r}": int(n) for (m, r), n in ev[ev.rule == "char_map"].groupby(["match", "replacement"]).size().items()
    }
    rep["skipped_exceptions"] = {k: int(v) for k, v in Counter(ev[ev.rule == "glued_sentence_skipped_exception"].match).most_common()}
    rep["rows_changed_beyond_strip"] = {f: int((df[f"{f}_raw"].str.strip() != df[f]).sum()) for f in FIELDS}
    rep["unique_texts"] = {
        f: {"raw_stripped": int(df[f"{f}_raw"].str.strip().nunique()), "cleaned": int(df[f].nunique())} for f in FIELDS
    }
    rep["empty_after_cleaning"] = {f: int(df[f].eq("").sum()) for f in FIELDS}
    examples = defaultdict(list)
    for e in events:
        if len(examples[e["rule"]]) < 12:
            examples[e["rule"]].append(e)
    rep["examples"] = dict(examples)
    return rep


def render_markdown(rep: dict, meta: dict) -> str:
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")  # noqa: E731
    L = ["# ViHealthQA – Cleaning report", "",
         f"- Generated: {meta['generated_at']}",
         f"- Raw dataset revision: `{meta.get('raw_git_revision') or 'unknown'}`", ""]
    L += ["## Raw files", "", "| Split | File | Rows | Expected | SHA-256 |", "|---|---|---|---|---|"]
    for s, f in meta["raw_files"].items():
        L.append(f"| {s} | {f['file']} | {f['rows']} | {meta['expected_counts'].get(s, '–')} | `{f['sha256'][:16]}…` |")
    L += ["", "## Raw text issues fixed by normalization (NFC, invisible chars, whitespace)", "",
          "| Field | Not NFC | Invisible chars | NBSP / special spaces | Changed by normalization |", "|---|---|---|---|---|"]
    for f, v in rep["raw_text_issues"].items():
        L.append(f"| {f} | {v['not_nfc']} | {v['has_invisible_chars']} | {v['has_nbsp_or_special_space']} | {v['changed_by_normalization']} |")
    L += ["", "## Repair rules", "", "| Rule | Question occ. (rows) | Answer occ. (rows) |", "|---|---|---|"]
    for rule, v in rep["rules"].items():
        L.append(f"| {rule} | {v['question']['occurrences']} ({v['question']['rows']}) | {v['answer']['occurrences']} ({v['answer']['rows']}) |")
    L += ["", "Character map breakdown: " + (", ".join(f"`{k}`: {v}" for k, v in rep["char_map_breakdown"].items()) or "none"), ""]
    L += ["Glued-sentence exceptions left untouched: " + (", ".join(f"`{k}` ×{v}" for k, v in rep["skipped_exceptions"].items()) or "none"), ""]
    L += ["## Effect", "", "| Field | Rows changed (beyond strip) | Unique raw | Unique cleaned | Empty after cleaning |", "|---|---|---|---|---|"]
    for f in FIELDS:
        u = rep["unique_texts"][f]
        L.append(f"| {f} | {rep['rows_changed_beyond_strip'][f]} | {u['raw_stripped']} | {u['cleaned']} | {rep['empty_after_cleaning'][f]} |")
    L += ["", "## Examples (first occurrences per rule)", ""]
    for rule, exs in rep["examples"].items():
        L += [f"### {rule}", "", "| Sample | Field | Match | Replacement | Context (before change) |", "|---|---|---|---|---|"]
        for e in exs:
            L.append(f"| {e['original_id']} | {e['field']} | `{esc(e['match'])}` | `{esc(e['replacement'])}` | …{esc(e['context'])}… |")
        L.append("")
    L += ["All individual changes are listed in `cleaning_events.jsonl`.", ""]
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--raw-dir", help="override data.raw_dir")
    ap.add_argument("--out-dir", help="override data.interim_dir")
    ap.add_argument("--allow-count-mismatch", action="store_true")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    dcfg = cfg["data"]
    raw_dir = Path(args.raw_dir) if args.raw_dir else ROOT / dcfg["raw_dir"]
    out_dir = Path(args.out_dir) if args.out_dir else ROOT / dcfg["interim_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    df, raw_files = load_raw_splits(raw_dir, dcfg["splits"], dcfg["columns"])
    expected = dcfg.get("expected_counts", {})
    mismatch = {s: (raw_files[s]["rows"], n) for s, n in expected.items() if raw_files[s]["rows"] != n}
    if mismatch:
        msg = f"Row counts differ from the research plan (actual, expected): {mismatch}"
        if not args.allow_count_mismatch:
            sys.exit(msg + "\nRe-run with --allow-count-mismatch after reviewing.")
        print("WARNING:", msg)

    cleaner = TextCleaner(CleaningConfig.from_dict(cfg.get("cleaning")))
    events: list[dict] = []
    for f in FIELDS:
        cleaned = []
        for oid, text in zip(df.original_id, df[f"{f}_raw"]):
            out, ev = cleaner.clean(text)
            cleaned.append(out)
            events += [{"original_id": oid, "field": f, **e} for e in ev]
        df[f] = cleaned

    report = build_report(df, events)
    meta = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "raw_git_revision": raw_git_revision(raw_dir),
        "raw_files": raw_files,
        "expected_counts": expected,
        "cleaning_config": cfg.get("cleaning"),
        "python": platform.python_version(),
        "pandas": pd.__version__,
    }
    write_jsonl(df[["original_id", "split", "raw_id", "row_index", "question", "answer", "link"]], out_dir / "samples_clean.jsonl")
    write_jsonl(events, out_dir / "cleaning_events.jsonl")
    write_json({"meta": meta, **{k: v for k, v in report.items() if k != "examples"}}, out_dir / "cleaning_report.json")
    write_text(render_markdown(report, meta), out_dir / "cleaning_report.md")

    n = Counter(e["rule"] for e in events)
    print(f"samples: {len(df)} | events: {dict(n)} | outputs -> {out_dir}")


if __name__ == "__main__":
    main()
