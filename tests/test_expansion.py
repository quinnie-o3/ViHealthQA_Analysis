"""KEQE / CSQE pipeline with a fake LLM (no GPU, no model download).

Checks fidelity to the official code (github.com/Yibin-Lei/CSQE, csqe.py): the message
builder fed with the original English templates reproduces the official messages exactly;
key-sentence extraction and expanded-query composition follow the official functions.
Also: example checking, approval gates, LLM cache and resume, E5 embedding averaging,
end-to-end run on a tiny synthetic dataset, and the test-split guard.
"""

import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))  # helpers of other test modules (a site-packages "tests" package may shadow ours)

from src.expansion.cache import LLMCache, call_seed  # noqa: E402
from src.expansion.csqe import ExpansionConfig, Expander  # noqa: E402
from src.expansion.dense_avg import averaged_query_vector  # noqa: E402
from src.expansion.example import build_example  # noqa: E402
from src.expansion.llm import Generation  # noqa: E402
from src.expansion.prompts import (NotApprovedError, PromptSet, csqe_messages, keqe_messages, load_example,  # noqa: E402
                                   load_prompts)
from src.expansion.text import compose_expanded_query, extract_key_sentences, truncate_words  # noqa: E402

# ---------------------------------------------------------------- official code (copied verbatim)
OFFICIAL_SYS = {
    "keqe": "You are a helpful assistant.",
    "csqe": "You are an efficient search assistant. I will provide you with a query and its initially retrieved documents.\
        You will begin by examining the initially retrieved documents and identifying the ones that are relevant, even partially, to the query.\
        Once the relevant documents are identified, you will extract the key sentences from each document that contribute to their relevance.",
}
INSTR = ("You will begin by examining the initially retrieved documents and identifying the ones that are relevant, even "
         "partially, to the query. Once the relevant documents are identified, you will extract the key sentences from each "
         "document that contribute to their relevance.")
EX_Q = "how are some sharks warm blooded"
EX_DOCS = ["Most sharks are cold-blooded. Actually the Salmon Shark is a warm blooded shark.",
           "Are sharks cold-blooded or warm-blooded? Endo vs Ecto.",
           "Great white sharks are some of the only warm blooded sharks.",
           "Salmon sharks can elevate their body temperatures by up to 20 degrees."]
EX_ANSWER = ('Based on the query "how are some sharks warm blooded", I have examined the initially retrieved documents. '
             'Here are the relevant documents and the key sentences extracted from each: \nDocument 1:\n'
             '"Actually the Salmon Shark is a warm blooded shark."')


def official_messages(query, top_passages, method):
    top = "\n".join([f"{idx+1}. {psg}" for idx, psg in enumerate(top_passages)])
    ex_user = "Query: \"" + EX_Q + "\"\nRetrieved documents:\n" + "\n".join(f"{i+1}. {d}" for i, d in enumerate(EX_DOCS)) + "\n\n" + INSTR
    if method == "keqe":
        return [{"role": "system", "content": OFFICIAL_SYS["keqe"]},
                {"role": "user", "content": f"Please write a passage to answer the question\nQuestion: {query}\nPassage:"}]
    return [{"role": "system", "content": OFFICIAL_SYS["csqe"]}, {"role": "user", "content": ex_user},
            {"role": "assistant", "content": EX_ANSWER},
            {"role": "user", "content": f"Query: \"{query}\"\nRetrieved documents:\n{top}\n\n{INSTR}"}]


def official_extract(response):
    return " ".join(re.findall(r'"([^"]*)"', response))


def official_compose(query, keqe, csqe=None):
    new_list = [query] * len(keqe) + keqe + ([official_extract(r) for r in csqe] if csqe is not None else [])
    return "\n".join(new_list).lower()


ENGLISH = PromptSet(OFFICIAL_SYS["keqe"], "Please write a passage to answer the question\nQuestion: {query}\nPassage:",
                    OFFICIAL_SYS["csqe"], "Query: \"{query}\"\nRetrieved documents:\n{documents}\n\n" + INSTR,
                    "Based on the query \"{query}\", ...", "Document", True)
EN_EXAMPLE = {"question": EX_Q, "docs": [{"text": d} for d in EX_DOCS], "answer": EX_ANSWER}


def test_messages_reproduce_official_code():
    q, docs = "What is {x} in covid-19?", ["doc one", "doc two"]
    assert keqe_messages(ENGLISH, q) == official_messages(q, docs, "keqe")
    assert csqe_messages(ENGLISH, q, docs, EN_EXAMPLE) == official_messages(q, docs, "csqe")


def test_key_sentences_and_expanded_query_match_official():
    answers = ['Dựa trên...\nTài liệu 1:\n"Câu A."\n"Câu B."\n\nTài liệu 3:\n"Câu C."', "không có ngoặc kép"]
    assert [extract_key_sentences(a) for a in answers] == [official_extract(a) for a in answers] == ["Câu A. Câu B. Câu C.", ""]
    q, keqe = "Sốt Cao?", ["Đoạn 1", "Đoạn 2"]
    assert compose_expanded_query(q, keqe) == official_compose(q, keqe)
    keys = [extract_key_sentences(a) for a in answers]
    assert compose_expanded_query(q, keqe, keys) == official_compose(q, keqe, answers)
    assert compose_expanded_query(q, keqe, keys).split("\n")[:2] == ["sốt cao?", "sốt cao?"]


def test_truncate_words_keeps_original_text():
    text = "Một, hai ba. Bốn năm sáu!"
    assert truncate_words(text, 3, segment=str.split) == ("Một, hai ba.", True)
    assert truncate_words(text, 10, segment=str.split) == (text, False)
    assert truncate_words("a , b", 1, segment=str.split) == ("a ,", True)  # punctuation is not counted


def test_truncation_matches_candidate_file():
    pytest.importorskip("underthesea")
    cand_p, corpus_p = ROOT / "docs/csqe/ung_vien_vi_du_mau.json", ROOT / "data/processed/corpus.jsonl"
    if not cand_p.exists() or not corpus_p.exists():
        pytest.skip("candidate file or processed corpus not available")
    corpus = {d["doc_id"]: d["text"] for d in map(json.loads, open(corpus_p, encoding="utf-8"))}
    for c in json.loads(cand_p.read_text(encoding="utf-8"))[:2]:
        for d in c["docs"]:
            assert truncate_words(corpus[d["doc_id"]], 128) == (d["text"], d["truncated"])


# ------------------------------------------------------------------------- approval gates
def test_vietnamese_prompt_file_and_gates(tmp_path):
    p = load_prompts(ROOT / "configs/csqe_prompts_vi.yaml", require_approved=False)
    assert "{query}" in p.keqe_user and "{documents}" in p.csqe_user and "{query}" in p.answer_opening
    assert "\n" not in p.csqe_system  # folded into one paragraph like the original
    cfg = yaml.safe_load((ROOT / "configs/csqe_prompts_vi.yaml").read_text(encoding="utf-8"))
    cfg["approved"] = False
    (tmp_path / "p.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    with pytest.raises(NotApprovedError):
        load_prompts(tmp_path / "p.yaml")
    with pytest.raises(NotApprovedError):
        load_example(tmp_path / "missing.json")
    (tmp_path / "e.json").write_text(json.dumps({"approved": False}), encoding="utf-8")
    with pytest.raises(NotApprovedError):
        load_example(tmp_path / "e.json")


# ------------------------------------------------------------------------- example checks
OPENING = ("Dựa trên truy vấn \"{query}\", tôi đã xem xét các tài liệu được truy xuất ban đầu. Dưới đây là các tài liệu "
           "liên quan và những câu then chốt được trích từ mỗi tài liệu:")
CANDS = [{"query_id": "q_1", "original_id": "train:1", "question": "Trẻ bị sốt cao phải làm gì?", "gold_rank": 2,
          "docs": [{"rank": r, "doc_id": f"doc_{r:05d}", "is_gold": r == 2, "truncated": False,
                    "text": f"Tài liệu số {r} nói về chủ đề {r}. Câu thứ hai \"có ngoặc\" của tài liệu {r}."}
                   for r in range(1, 11)]}]


def filled(rows, answer):
    table = "\n".join(f"| {n} | {r} | doc_{r:05d} | {lab} |" for n, r, lab in rows)
    return (f"# Ví dụ\n\nNgười soạn: Yến Nhi\nNgày: 20/12/2026\n\n## 1. Câu hỏi được chọn\n\nỨng viên số (1–5): 1\n"
            f"query_id: q_1\nLý do chọn (1–2 câu): rõ ràng\n\n## 2. Các tài liệu\n\n| Số | Hạng | doc_id | Đánh giá |\n"
            f"|---|---|---|---|\n{table}\n\n## 3. Câu trả lời mẫu\n\nViết vào khung:\n\n```\n{answer}\n```\n\n## 4. Ghi chú\n")


ROWS = [(1, 1, "liên quan một phần"), (2, 2, "liên quan"), (3, 5, "không liên quan"), (4, 7, "không liên quan")]
GOOD = (OPENING.replace("{query}", "Trẻ bị sốt cao phải làm gì?") +
        "\nTài liệu 1:\n\"Tài liệu số 1 nói về chủ đề 1.\"\n\nTài liệu 2:\n\"Câu thứ hai có ngoặc của tài liệu 2.\"")


def test_example_valid():
    ex, errors = build_example(filled(ROWS, GOOD), CANDS, OPENING)
    assert errors == []
    assert [d["doc_id"] for d in ex["docs"]] == ["doc_00001", "doc_00002", "doc_00005", "doc_00007"]
    assert ex["key_sentences"] == {"1": ["Tài liệu số 1 nói về chủ đề 1."], "2": ["Câu thứ hai có ngoặc của tài liệu 2."]}
    assert ex["answer"].startswith("Dựa trên truy vấn") and ex["question"] == CANDS[0]["question"]


@pytest.mark.parametrize("rows,answer,needle", [
    (ROWS, GOOD.replace("chủ đề 1.", "chủ đề một."), "nguyên văn"),
    (ROWS, GOOD.replace("Tài liệu 2:", "Tài liệu 5:"), "1–4"),
    (ROWS, GOOD.replace("Tài liệu 2:", "Tài liệu 3:"), "không liên quan"),
    (ROWS, GOOD.replace("truy vấn", "câu hỏi", 1), "mở đầu"),
    (ROWS, GOOD.replace('"Tài liệu số 1 nói về chủ đề 1."', "Tài liệu số 1 nói về chủ đề 1."), "ngoặc kép"),
    ([(1, 1, "liên quan"), (2, 3, "liên quan"), (3, 5, "không liên quan"), (4, 7, "không liên quan")], GOOD, "★"),
    ([(1, 2, "liên quan"), (2, 1, "liên quan"), (3, 5, "không liên quan"), (4, 7, "không liên quan")], GOOD, "thứ tự"),
    ([(1, 1, "liên quan"), (2, 2, "liên quan"), (3, 5, "một phần"), (4, 7, "liên quan")], GOOD, "ít nhất 1"),
])
def test_example_errors(rows, answer, needle):
    _, errors = build_example(filled(rows, answer), CANDS, OPENING)
    assert any(needle in e for e in errors), errors


# ------------------------------------------------------------------------- LLM + cache
class FakeLLM:
    def __init__(self):
        self.calls = []
        self.sampling = []

    def generate(self, messages, n, seed, temperature=1.0, top_p=1.0, max_new_tokens=1024, top_k=0,
                 repetition_penalty=1.0):
        self.calls.append((messages, n, seed))
        self.sampling.append({"temperature": temperature, "top_p": top_p, "top_k": top_k,
                              "repetition_penalty": repetition_penalty, "max_new_tokens": max_new_tokens})
        q = messages[-1]["content"]
        if messages[0]["content"].startswith("Bạn là một trợ lý hữu ích") or "passage" in messages[0]["content"]:
            texts = [f"Đoạn văn {seed % 97}-{i}: sốt cao cần uống thuốc hạ sốt" for i in range(n)]
        else:  # CSQE: quote the first sentence of document 2 of the real query
            doc2 = q.split("\n2. ", 1)[1].split(". ")[0] + "." if "\n2. " in q else ""
            texts = [f"Dựa trên...\nTài liệu 2:\n\"{doc2}\"" if i == 0 else "Không có tài liệu liên quan." for i in range(n)]
        return Generation(texts, 100, [10] * n, 0.5)


VI = load_prompts(ROOT / "configs/csqe_prompts_vi.yaml", require_approved=False)
VI_EXAMPLE = {"question": "câu hỏi mẫu", "docs": [{"text": "a"}, {"text": "b"}], "answer": "trả lời mẫu"}
IDENT = {"model": "fake", "revision": "0", "quantization": "none"}


def make_expander(path, llm=None, seed=1, share=False, example=VI_EXAMPLE, load_llm=None):
    cfg = ExpansionConfig(share_keqe=share)
    return Expander(llm, LLMCache(path), VI, example, cfg, seed, IDENT, load_llm)


def test_sampling_parameters_reach_the_llm(tmp_path):
    c = yaml.safe_load((ROOT / "configs/rq1.yaml").read_text(encoding="utf-8"))["csqe"]
    qwen = {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "repetition_penalty": 1.05, "max_new_tokens": 1024}
    paper = {"temperature": 1.0, "top_p": 1.0, "top_k": None, "repetition_penalty": 1.0, "max_new_tokens": 1024}
    path = tmp_path / "c.jsonl"
    for want in (qwen, paper):  # same cache file: the other setting must never be reused
        cfg = ExpansionConfig.from_cfg({**c, **want})
        llm = FakeLLM()
        ex = Expander(llm, LLMCache(path), VI, VI_EXAMPLE, cfg, 1, IDENT)
        ex.expand("q_1", "Trẻ sốt cao?", ["a. b.", "c. d."], ["bm25_keqe", "bm25_csqe"])
        assert llm.sampling == [{**want, "top_k": want["top_k"] or 0}] * 3
        assert ex.calls_generated == 3 and ex.calls_cached == 0
    assert ExpansionConfig.from_cfg(c).sampling() == qwen  # the approved project setting


def test_expander_counts_and_cache_resume(tmp_path):
    llm = FakeLLM()
    ex = make_expander(tmp_path / "c.jsonl", llm)
    docs = ["Sốt cao ở trẻ. Đi khám.", "Hạ sốt bằng paracetamol. Uống nhiều nước.", "Ho khan."]
    out = ex.expand("q_1", "Trẻ sốt cao?", docs, ["bm25_keqe", "bm25_csqe", "e5_csqe"])
    assert [c[1] for c in llm.calls] == [5, 2, 2]  # keqe, csqe_keqe, csqe_extract (option a: independent)
    assert len(out["keqe"]["keqe"]) == 5 and len(out["csqe"]["keqe"]) == 2
    assert out["csqe"]["key_sentences"] == ["Hạ sốt bằng paracetamol.", ""]
    assert out["csqe"]["expanded_query"] == official_compose("Trẻ sốt cao?", out["csqe"]["keqe"], out["csqe"]["extract_raw"])
    assert out["keqe"]["expanded_query"].count("trẻ sốt cao?") == 5
    assert out["csqe"]["llm_seconds"] == 1.0
    assert "2. Hạ sốt bằng paracetamol." in llm.calls[2][0][-1]["content"]
    assert llm.calls[2][0][2] == {"role": "assistant", "content": "trả lời mẫu"}
    seeds = [c[2] for c in llm.calls]
    assert len(set(seeds)) == 3 and seeds[0] == call_seed(1, "q_1", "keqe")

    def no_llm():
        raise AssertionError("must not load the LLM on a full cache hit")
    again = make_expander(tmp_path / "c.jsonl", None, load_llm=no_llm).expand("q_1", "Trẻ sốt cao?", docs,
                                                                               ["bm25_keqe", "bm25_csqe"])
    assert again["csqe"]["expanded_query"] == out["csqe"]["expanded_query"]

    llm2 = FakeLLM()
    make_expander(tmp_path / "c.jsonl", llm2, seed=2).expand("q_1", "Trẻ sốt cao?", docs, ["bm25_csqe"])
    assert len(llm2.calls) == 2  # other seed -> new generations
    llm3 = FakeLLM()
    make_expander(tmp_path / "c.jsonl", llm3, example={**VI_EXAMPLE, "answer": "khác"}).expand(
        "q_1", "Trẻ sốt cao?", docs, ["bm25_csqe"])
    assert [c[1] for c in llm3.calls] == [2]  # changed example -> only the CSQE prompt is regenerated


def test_share_keqe_option(tmp_path):
    llm = FakeLLM()
    out = make_expander(tmp_path / "c.jsonl", llm, share=True).expand("q_1", "Sốt?", ["x. y", "z. w"],
                                                                      ["bm25_keqe", "bm25_csqe"])
    assert [c[1] for c in llm.calls] == [5, 2]
    assert out["csqe"]["keqe"] == out["keqe"]["keqe"][:2]


# ------------------------------------------------------------------------- dense averaging
def test_averaged_embedding():
    from test_dense_hybrid import FakeEncoder
    from src.retrieval.dense import DenseRetriever

    d = DenseRetriever(["doc_1", "doc_2"], index="numpy", encoder=FakeEncoder()).build(["sốt cao", "ho khan"])
    v, used = averaged_query_vector(d, "sốt", ["uống thuốc", "", "  "], "passage: ")
    assert used == 1 and d.encoder.seen[-2:] == ["query: sốt", "passage: uống thuốc"]
    e = d.encoder.encode(["query: sốt", "passage: uống thuốc"])
    m = e.mean(0)
    assert np.allclose(v, m / np.linalg.norm(m), atol=1e-6)


# ------------------------------------------------------------------------- end to end
def tiny_project(tmp_path, approved=True):
    proc = tmp_path / "data/processed"
    proc.mkdir(parents=True)
    docs = ["Sốt cao ở trẻ cần đi khám bác sĩ. Theo dõi nhiệt độ.", "Hạ sốt bằng paracetamol. Uống nhiều nước.",
            "Ho khan kéo dài nên chụp phổi. Tránh khói thuốc.", "Đau đầu nên nghỉ ngơi. Ngủ đủ giấc.",
            "Tiêm vắc xin đúng lịch cho trẻ. Theo dõi sau tiêm.", "Đau bụng đi ngoài cần bù nước. Ăn chín uống sôi."]
    ids = [f"doc_{i:05d}" for i in range(1, 7)]
    qs = [("q_1", "Trẻ sốt cao uống thuốc gì?", "doc_00002"), ("q_2", "Ho khan lâu ngày phải làm sao?", "doc_00003"),
          ("q_3", "Đau đầu mất ngủ?", "doc_00004"), ("q_9", "Tiêm vắc xin?", "doc_00005")]
    w = lambda name, rows: (proc / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    w("corpus.jsonl", [{"doc_id": i, "text": t} for i, t in zip(ids, docs)])
    w("queries.jsonl", [{"query_id": q, "text": t, "split": "test" if q == "q_9" else "dev"} for q, t, _ in qs])
    w("qrels.jsonl", [{"query_id": q, "doc_id": d, "relevance": 1} for q, _, d in qs])
    (proc / "dev_query_ids.json").write_text(json.dumps({"query_ids": ["q_1", "q_2", "q_3"]}), encoding="utf-8")
    (proc / "manifest.json").write_text(json.dumps({"corpus_version": "tiny"}), encoding="utf-8")
    (tmp_path / "configs").mkdir()
    shutil.copy(ROOT / "configs/csqe_prompts_vi.yaml", tmp_path / "configs/csqe_prompts_vi.yaml")
    if approved:
        p = tmp_path / "configs/csqe_prompts_vi.yaml"
        p.write_text(p.read_text(encoding="utf-8").replace("approved: false", "approved: true"), encoding="utf-8")
    (tmp_path / "configs/csqe_example_vi.json").write_text(json.dumps({**VI_EXAMPLE, "approved": approved, "query_id": "q_x"},
                                                                      ensure_ascii=False), encoding="utf-8")
    cfg = yaml.safe_load((ROOT / "configs/rq1.yaml").read_text(encoding="utf-8"))
    cfg["bm25"]["tokenizer"] = "syllable"
    cfg["retrieval"]["smoke_queries"] = 2
    cfg["evaluation"].update({"bootstrap_resamples": 50, "latency_warmup_queries": 0})
    cfg["csqe"]["keep_passage_num"] = 3
    return cfg


def test_run_end_to_end_resume_and_guards(tmp_path):
    pytest.importorskip("bm25s")
    pytest.importorskip("underthesea")
    sys.path.insert(0, str(ROOT / "scripts"))
    from run_csqe import run
    from test_dense_hybrid import FakeEncoder

    cfg = tiny_project(tmp_path)
    llm = FakeLLM()
    kw = dict(llm_identity=IDENT, dense_encoder=FakeEncoder(), root=tmp_path)
    s = run(cfg, "dev_subset", 1, ["bm25_keqe", "bm25_csqe", "e5_csqe"], tmp_path / "cache", llm=llm, **kw)
    assert set(s) == {"bm25_keqe_s1", "bm25_csqe_s1", "e5_csqe_s1"}
    assert len(llm.calls) == 3 * 3
    stage = tmp_path / "outputs/rq1/dev"
    meta = json.loads((stage / "bm25_csqe_s1_run_meta.json").read_text(encoding="utf-8"))
    assert meta["failed_queries"] == [] and meta["llm_calls_generated_this_run"] == 9
    rec = [json.loads(x) for x in open(stage / "bm25_csqe_s1_expansions.jsonl", encoding="utf-8")]
    assert len(rec) == 3 and rec[0]["time_ms"]["llm"] == 1000.0 and len(rec[0]["first_round_doc_ids"]) <= 3
    res = [json.loads(x) for x in open(stage / "e5_csqe_s1_results.jsonl", encoding="utf-8")]
    assert all(r["latency_ms"] >= 1000.0 for r in res) and all(len(r["doc_ids"]) == 6 for r in res)

    def no_llm():
        raise AssertionError("resume must not need the LLM")
    s2 = run(cfg, "smoke", 1, ["bm25_csqe"], tmp_path / "cache", load_llm=no_llm, **kw)  # smoke ⊂ dev: all cached
    assert s2["bm25_csqe_s1"]["n_queries_scored"] == 2

    with pytest.raises(SystemExit):
        run(cfg, "test", 1, ["bm25_csqe"], tmp_path / "cache", llm=FakeLLM(), **kw)
    cfg2 = tiny_project(tmp_path / "unapproved", approved=False)
    with pytest.raises(NotApprovedError):
        run(cfg2, "smoke", 1, ["bm25_csqe"], tmp_path / "cache2", llm=FakeLLM(), llm_identity=IDENT,
            root=tmp_path / "unapproved")


class BrokenLLM(FakeLLM):
    def generate(self, *a, **k):
        raise MemoryError("CUDA out of memory")


def test_llm_failure_stops_run_without_results(tmp_path):
    pytest.importorskip("bm25s")
    pytest.importorskip("underthesea")
    sys.path.insert(0, str(ROOT / "scripts"))
    from run_csqe import run

    cfg = tiny_project(tmp_path)
    with pytest.raises(RuntimeError, match="No results written"):
        run(cfg, "smoke", 1, ["bm25_csqe"], tmp_path / "cache", llm=BrokenLLM(), llm_identity=IDENT, root=tmp_path)
    assert not list((tmp_path / "outputs/rq1/smoke").glob("bm25_csqe_*")) if (tmp_path / "outputs/rq1/smoke").exists() else True

    def cannot_load():
        raise OSError("model download failed")
    with pytest.raises(RuntimeError, match="OSError"):
        run(cfg, "smoke", 1, ["bm25_keqe"], tmp_path / "cache", load_llm=cannot_load, llm_identity=IDENT, root=tmp_path)
