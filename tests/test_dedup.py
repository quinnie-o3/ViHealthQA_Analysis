import sys
import unicodedata
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.dedup import build_report, deduplicate  # noqa: E402
from src.preprocessing.normalize import normalize_text  # noqa: E402

SPLITS = ["train", "dev", "test"]


def make_df(rows):
    df = pd.DataFrame(rows, columns=["split", "raw_id", "question_raw", "answer_raw"])
    df["row_index"] = df.groupby("split").cumcount()
    df["link"] = ""
    df["original_id"] = df["split"] + ":" + df["raw_id"]
    df["question"] = df["question_raw"].map(normalize_text)  # dedup runs on cleaned text
    df["answer"] = df["answer_raw"].map(normalize_text)
    return df


def test_normalize_nfc_invisible_whitespace():
    decomposed = unicodedata.normalize("NFD", "bệnh viêm gan")
    assert decomposed != "bệnh viêm gan"
    assert normalize_text(decomposed) == "bệnh viêm gan"
    assert normalize_text("  không\u200b  đau\n\tđầu ") == "không đau đầu"
    assert normalize_text("liều 2,5 mg\x00") == "liều 2,5 mg"
    assert normalize_text("Không Được") == "Không Được"  # case kept
    assert normalize_text(None) == ""


@pytest.fixture
def toy():
    nfd_answer = unicodedata.normalize("NFD", "Uống thuốc hạ sốt.")
    df = make_df([
        ("train", "1", "Sốt cao phải làm sao?", "Uống thuốc hạ sốt."),
        ("train", "2", "Đau đầu?", "Nghỉ ngơi."),
        ("dev", "1", "Trẻ sốt thì sao?", nfd_answer),           # same answer as train:1 after NFC
        ("test", "1", "Sốt cao phải làm sao?", "Uống thuốc hạ sốt."),  # same pair as train:1
        ("test", "2", "Đau đầu?", "Đi khám bác sĩ."),          # same question, other answer
    ])
    return deduplicate(df, SPLITS)


def test_ids_and_answer_merge(toy):
    t, answers = toy
    assert t.query_id.tolist() == ["q_00001", "q_00002", "q_00003", "q_00004", "q_00005"]
    assert t.original_id.tolist() == ["train:1", "train:2", "dev:1", "test:1", "test:2"]
    assert t.doc_id.tolist() == ["doc_00001", "doc_00002", "doc_00001", "doc_00001", "doc_00003"]
    assert len(answers) == 3
    a1 = answers.set_index("doc_id").loc["doc_00001"]
    assert a1.n_occurrences == 3 and a1.splits == SPLITS


def test_every_query_keeps_its_own_answer(toy):
    t, answers = toy
    text = answers.set_index("doc_id").text
    assert (t.doc_id.map(text) == t.answer).all()


def test_flags(toy):
    t, _ = toy
    r = t.set_index("original_id")
    assert r.loc["test:1", "pair_in_other_splits"] == ["train"]
    assert r.loc["dev:1", "pair_in_other_splits"] == []
    assert r.loc["dev:1", "answer_in_other_splits"] == ["train", "test"]
    assert r.loc["test:2", "question_in_other_splits"] == ["train"]
    assert r.loc["test:2", "question_n_distinct_answers"] == 2
    assert not r.answer_dup_within_split.any()


def test_report(toy):
    t, answers = toy
    rep = build_report(t, answers, SPLITS)
    assert rep["answers"]["unique"] == 3 and rep["answers"]["redundant_rows"] == 2
    assert rep["pairs"]["redundant_rows"] == 1
    assert rep["questions_with_multiple_distinct_answers"]["n_questions"] == 1
    assert rep["eval_query_overlap_with_train"]["test"]["pair_seen_in_train"] == 1
    assert rep["cross_split_shared_unique_items"]["train-test"]["questions"] == 2


def test_raw_input_not_modified():
    df = make_df([("train", "1", " A\u200b ", " B ")])
    before = df.copy()
    deduplicate(df, SPLITS)
    pd.testing.assert_frame_equal(df, before)


def test_empty_answer_gets_no_doc():
    df = make_df([("train", "1", "Hỏi?", "   "), ("train", "2", "Hỏi 2?", "Đáp")])
    t, answers = deduplicate(df, SPLITS)
    assert t.doc_id.tolist() == [None, "doc_00001"]
    assert len(answers) == 1
