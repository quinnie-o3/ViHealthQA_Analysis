"""Each corruption of a valid processed directory must be caught by its check."""

import json
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.build import build_files  # noqa: E402
from src.preprocessing.dedup import deduplicate  # noqa: E402
from src.preprocessing.loader import sha256_file  # noqa: E402
from src.preprocessing.utils import write_json, write_jsonl  # noqa: E402
from src.preprocessing.validate import validate  # noqa: E402

SPLITS = ["train", "dev", "test"]
CFG = {"data": {"splits": {s: f"{s}.csv" for s in SPLITS}, "expected_counts": {"train": 2, "dev": 1, "test": 2}},
       "validation": {"allowed_question_in_corpus": ["test:2"]}}


def write_dir(tmp: Path) -> Path:
    rows = [("train", "1", "Sốt cao?", "Uống thuốc hạ sốt."), ("train", "2", "Đau đầu?", "Nghỉ ngơi."),
            ("dev", "1", "Trẻ sốt?", "Uống thuốc hạ sốt."), ("test", "1", "Ho?", "Đi khám."),
            ("test", "2", "Ho lâu?", "Ho lâu?")]
    df = pd.DataFrame(rows, columns=["split", "raw_id", "question", "answer"])
    df["row_index"] = df.groupby("split").cumcount()
    df["original_id"] = df.split + ":" + df.raw_id
    df["link"] = ""
    s, a = deduplicate(df, SPLITS)
    nd = pd.DataFrame({"query_id": s.query_id, "gt_near_duplicate_docs": [[] for _ in range(len(s))],
                       "gt_has_equivalent_variant": False,
                       "question_near_duplicates_other_splits": [[] for _ in range(len(s))]})
    files = build_files(s, a, pd.DataFrame(columns=["original_id", "field", "type"]), nd)
    for name, frame in files.items():
        write_jsonl(frame, tmp / f"{name}.jsonl")
    write_json({"outputs_sha256": {f"{n}.jsonl": sha256_file(tmp / f"{n}.jsonl") for n in files}}, tmp / "build_summary.json")
    return tmp


def failed(tmp, raw_ids=None):
    checks, _ = validate(tmp, CFG, raw_ids)
    return {c.name for c in checks if c.status == "fail"}


def edit(path: Path, fn):
    recs = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    recs = fn(recs)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")


@pytest.fixture
def d(tmp_path):
    return write_dir(tmp_path)


def test_valid_directory_passes(d):
    assert failed(d, {"train:1", "train:2", "dev:1", "test:1", "test:2"}) == set()


CORRUPTIONS = {
    "duplicate doc id": ("corpus", lambda r: r + [dict(r[0], text="khác")], {"unique_doc_ids"}),
    "empty document": ("corpus", lambda r: [dict(r[0], text=" ")] + r[1:], {"no_empty_documents", "texts_normalized"}),
    "non-NFC text": ("queries", lambda r: [dict(r[0], text=unicodedata.normalize("NFD", "Sốt cao?"))] + r[1:], {"texts_normalized"}),
    "missing qrel": ("qrels", lambda r: r[1:], {"one_qrel_per_query"}),
    "two qrels": ("qrels", lambda r: r + [dict(r[0], doc_id=r[1]["doc_id"])], {"one_qrel_per_query", "metadata_consistent", "doc_sources_consistent"}),
    "unknown doc": ("qrels", lambda r: [dict(r[0], doc_id="doc_99999")] + r[1:], {"qrels_reference_existing_ids"}),
    "relevance 2": ("qrels", lambda r: [dict(r[0], relevance=2)] + r[1:], {"relevance_values"}),
    "bad split": ("queries", lambda r: [dict(r[0], split="valid")] + r[1:], {"split_values"}),
    "question indexed": ("corpus", lambda r: r + [{"doc_id": "doc_00099", "text": "Sốt cao?"}], {"questions_not_indexed", "no_orphan_documents"}),
}


@pytest.mark.parametrize("name", CORRUPTIONS)
def test_corruptions_are_caught(d, name):
    file, fn, expected = CORRUPTIONS[name]
    edit(d / f"{file}.jsonl", fn)
    got = failed(d)
    assert expected <= got, (name, got)
    assert "unchanged_since_build" in got  # any edit after the build is detected


def test_split_counts_and_traceability(d):
    edit(d / "queries.jsonl", lambda r: r)  # rewrite without change of content
    assert "split_counts" not in failed(d)
    assert "traceable_to_raw" in failed(d, {"train:1"})


def test_allowed_exception_only(d):
    cfg = {**CFG, "validation": {"allowed_question_in_corpus": []}}
    checks, _ = validate(d, cfg)
    assert {c.name for c in checks if c.status == "fail"} == {"questions_not_indexed"}
