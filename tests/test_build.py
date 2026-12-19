import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.build import build_files  # noqa: E402
from src.preprocessing.dedup import deduplicate  # noqa: E402

SPLITS = ["train", "dev", "test"]


def toy():
    rows = [
        ("train", "1", "Sốt cao phải làm sao?", "Uống thuốc hạ sốt."),
        ("train", "2", "Em tên Hoàng, đau đầu?", "Nghỉ ngơi."),
        ("dev", "1", "Trẻ sốt thì sao?", "Uống thuốc hạ sốt."),
        ("test", "1", "Đau bụng?", ""),                       # empty answer -> excluded
        ("test", "2", "Đau đầu?", "Đi khám bác sĩ."),
        ("test", "3", "Ho lâu ngày?", "Ho lâu ngày?"),         # answer is a copy of the question
    ]
    df = pd.DataFrame(rows, columns=["split", "raw_id", "question", "answer"])
    df["row_index"] = df.groupby("split").cumcount()
    df["original_id"] = df.split + ":" + df.raw_id
    df["link"] = ""
    samples, answers = deduplicate(df, SPLITS)
    pii = pd.DataFrame([{"original_id": "train:2", "field": "question", "type": "self_introduced_name"},
                        {"original_id": "train:1", "field": "answer", "type": "age_mention"}])
    nd = pd.DataFrame({"query_id": samples.query_id,
                       "gt_near_duplicate_docs": [[] for _ in range(len(samples))],
                       "gt_has_equivalent_variant": False,
                       "question_near_duplicates_other_splits": [[] for _ in range(len(samples))]})
    return samples, build_files(samples, answers, pii, nd)


def test_corpus_queries_qrels():
    samples, f = toy()
    assert f["corpus"].doc_id.tolist() == ["doc_00001", "doc_00002", "doc_00003", "doc_00004"]
    assert list(f["corpus"].columns) == ["doc_id", "text"]
    assert list(f["queries"].columns) == ["query_id", "text", "split", "original_id"]
    assert f["queries"].original_id.tolist() == ["train:1", "train:2", "dev:1", "test:2", "test:3"]
    assert list(f["qrels"].columns) == ["query_id", "doc_id", "relevance"]
    assert (f["qrels"].relevance == 1).all()
    assert f["qrels"].query_id.is_unique


def test_each_query_points_to_its_own_answer():
    samples, f = toy()
    text = f["corpus"].set_index("doc_id").text
    gold = samples.set_index("query_id").answer
    for r in f["qrels"].itertuples():
        assert text[r.doc_id] == gold[r.query_id]


def test_answer_question_copy_flags():
    _, f = toy()
    m = f["query_metadata"].set_index("original_id")
    assert m.loc["test:3", "answer_equals_question"] and m.loc["test:3", "answer_contains_question"]
    assert not m.loc["test:2", "answer_equals_question"]
    # the only question that appears verbatim in the corpus is the copied one
    assert set(f["queries"].text) & set(f["corpus"].text) == {"Ho lâu ngày?"}


def test_excluded_rows():
    _, f = toy()
    assert f["excluded_rows"].to_dict("records") == [
        {"query_id": "q_00004", "original_id": "test:1", "split": "test", "reason": "empty_answer"}]


def test_metadata_and_sources():
    _, f = toy()
    m = f["query_metadata"].set_index("original_id")
    assert m.loc["train:2", "question_pii_types"] == ["self_introduced_name"]
    assert m.loc["dev:1", "answer_in_other_splits"] == ["train"]
    ds = f["doc_sources"].set_index("doc_id")
    assert ds.loc["doc_00001", "original_ids"] == ["train:1", "dev:1"]
    assert ds.loc["doc_00001", "splits"] == ["train", "dev"]
    assert ds.loc["doc_00001", "pii_types"] == ["age_mention"]
