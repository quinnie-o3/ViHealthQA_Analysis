"""Query expansion with an LLM: BM25+KEQE, BM25+CSQE and E5+CSQE (Lei et al., EACL 2024).

Usage (from the repository root, on a GPU machine such as Colab T4):
    python scripts/run_csqe.py --queries smoke --seed 1
    python scripts/run_csqe.py --queries dev_subset --seed 1 --cache-dir /content/drive/MyDrive/vihealthqa_llm_cache
    python scripts/run_csqe.py --queries dev_subset --seed 2 --conditions bm25_csqe e5_csqe

Pipeline per query (one query at a time, as for the baselines):
  1. BM25 (same index and settings as the BM25 baseline) -> top `csqe.keep_passage_num` documents,
     each cut to `csqe.max_doc_words` words;
  2. LLM calls (Qwen2.5-7B-Instruct, 4-bit), read from / written to the LLM cache
     (<cache-dir>/seed<seed>.jsonl): a stopped run resumes where it stopped, and a finished
     run can be re-scored without a GPU;
  3. second retrieval: BM25 with the expanded query (bm25_keqe, bm25_csqe) or E5 with the
     averaged query embedding (e5_csqe), depth = retrieval.depth.

Refuses to run if the prompt translation or the one-shot example has not been approved
(configs/csqe_prompts_vi.yaml, configs/csqe_example_vi.json) and refuses the test split without --final.

Writes to outputs/rq1/<stage>/, for each condition <c> (name <c>_s<seed>):
    <name>_results.jsonl      ranked doc ids + scores + end-to-end latency per query
    <name>_expansions.jsonl   BM25 top-k ids, LLM answers, key sentences, expanded query, time breakdown
    <name>_run_meta.json      configuration, model, prompt/example hashes, timings, expansion statistics
    <name>_eval_<queries>_original/   per-query metrics and summary (with 95% CIs)
Latency = BM25 first round + LLM generation time (as recorded when generated) + second retrieval.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys

# bm25s initializes JAX at import time when JAX is installed (Colab), and JAX then pre-allocates 75% of the GPU
# memory in this process, leaving too little for the LLM. BM25 here never needs JAX: keep it on the CPU.
os.environ.setdefault("JAX_PLATFORMS", "cpu")
os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.latency import hardware_info, summarize_latency  # noqa: E402
from src.evaluation.pipeline import QUERY_SETS, evaluate_and_save, print_summary, query_ids  # noqa: E402
from src.evaluation.runs import QueryResult, read_run, write_run  # noqa: E402
from src.expansion.cache import LLMCache  # noqa: E402
from src.expansion.csqe import CONDITIONS, ExpansionConfig, Expander  # noqa: E402
from src.expansion.dense_avg import search_averaged  # noqa: E402
from src.expansion.prompts import NotApprovedError, load_example, load_prompts  # noqa: E402
from src.expansion.text import truncate_words  # noqa: E402
from src.preprocessing.utils import load_config, read_jsonl, write_json  # noqa: E402
from src.retrieval.bm25 import BM25Retriever  # noqa: E402
from src.retrieval.runner import STAGE_DIR  # noqa: E402
from src.retrieval.tokenize import VietnameseTokenizer  # noqa: E402


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


def _stats(values: list[float]) -> dict:
    v = [x for x in values if x is not None]
    if not v:
        return {"n": 0}
    return {"n": len(v), "mean": round(statistics.mean(v), 3), "median": round(statistics.median(v), 3),
            "min": round(min(v), 3), "max": round(max(v), 3)}


def build_dense(cfg: dict, corpus: list[dict], encoder=None):
    from src.retrieval.dense import DenseRetriever

    d = cfg["dense"]
    r = DenseRetriever([x["doc_id"] for x in corpus], d["model"], d["revision"], d["max_seq_length"], d["query_prefix"],
                       d["passage_prefix"], d["normalize"], d["batch_size"], d["dtype"], d["device"],
                       d["index"] if encoder is None else "numpy", encoder=encoder)
    return r.build([x["text"] for x in corpus], cache_dir=ROOT / d["embedding_cache_dir"] if encoder is None else None)


def run(cfg: dict, queries_name: str, seed: int, conditions: list[str], cache_dir: Path, *, final: bool = False,
        tag: str = "", llm=None, llm_identity: dict | None = None, load_llm=None, dense_encoder=None,
        require_approved: bool = True, root: Path = ROOT) -> dict:
    ccfg = cfg["csqe"]
    processed = root / cfg["data"]["processed_dir"]
    ids = query_ids(queries_name, processed, cfg, final)
    unknown = set(conditions) - set(CONDITIONS)
    if unknown:
        sys.exit(f"unknown conditions {sorted(unknown)} (choose from {CONDITIONS})")
    prompts = load_prompts(root / ccfg["prompts"], require_approved)
    example = load_example(root / ccfg["example"], require_approved)
    ecfg = ExpansionConfig.from_cfg(ccfg)

    corpus = read_jsonl(processed / "corpus.jsonl")
    text_of = {d["doc_id"]: d["text"] for d in corpus}
    queries = {q["query_id"]: q["text"] for q in read_jsonl(processed / "queries.jsonl")}
    bcfg = cfg["bm25"]
    bm25 = BM25Retriever([d["doc_id"] for d in corpus], VietnameseTokenizer(bcfg["tokenizer"], bcfg["lowercase"],
                         bcfg["drop_punctuation"]), bcfg["k1"], bcfg["b"], bcfg["method"])
    print(f"building BM25 index ({bcfg['method']}, k1={bcfg['k1']}, b={bcfg['b']}) ...", flush=True)
    bm25.build([d["text"] for d in corpus], cache_dir=root / cfg["retrieval"]["cache_dir"] / "bm25")
    dense = None
    if "e5_csqe" in conditions:
        print("loading E5 and the corpus embeddings (cached after the first run) ...", flush=True)
        dense = build_dense(cfg, corpus, dense_encoder)

    if llm_identity is None:
        from src.retrieval.dense import resolve_revision

        lcfg = ccfg["llm"]
        llm_identity = {"model": lcfg["model"], "revision": resolve_revision(lcfg["model"], lcfg["revision"]),
                        "quantization": lcfg["quantization"]}
    if load_llm is None and llm is None:
        def load_llm():
            from src.expansion.llm import QwenHF

            print(f"loading {llm_identity['model']} ({llm_identity['quantization']}) ...", flush=True)
            return QwenHF(llm_identity["model"], llm_identity["revision"], llm_identity["quantization"]).load()
    cache = LLMCache(cache_dir / f"seed{seed}.jsonl")
    print(f"LLM cache {cache.path}: {len(cache)} calls already stored", flush=True)
    expander = Expander(llm, cache, prompts, example, ecfg, seed, llm_identity, load_llm)

    depth = min(cfg["retrieval"]["depth"], len(corpus))
    k0 = ccfg["keep_passage_num"]
    stage = root / cfg["retrieval"]["output_dir"] / STAGE_DIR[queries_name]
    stage.mkdir(parents=True, exist_ok=True)
    baseline_run = stage / "bm25_results.jsonl"
    baseline = read_run(baseline_run) if baseline_run.exists() else {}
    trunc_cache: dict[str, tuple[str, bool]] = {}
    results = {c: [] for c in conditions}
    records = {c: [] for c in conditions}
    first_round_mismatch = []
    t_start = time.perf_counter()
    for i, q in enumerate(ids, start=1):
        first = bm25.search(q, queries[q], k0)
        if q in baseline and baseline[q].doc_ids[:k0] != first.doc_ids:
            first_round_mismatch.append(q)
        for d in first.doc_ids:
            if d not in trunc_cache:
                trunc_cache[d] = truncate_words(text_of[d], ccfg["max_doc_words"])
        docs = [trunc_cache[d][0] for d in first.doc_ids]
        try:
            exp = expander.expand(q, queries[q], docs, conditions)
        except Exception as e:  # noqa: BLE001
            # An LLM failure (model cannot load, CUDA out of memory, ...) stops the whole run: no result file is
            # written, so a broken run can never be scored as zeros. Finished calls stay in the cache -> rerun resumes.
            raise RuntimeError(f"LLM step failed at query {q} ({i}/{len(ids)}): {type(e).__name__}: {e}. "
                               f"No results written; {len(cache)} calls are in {cache.path} – fix and rerun to resume.") from e
        err = None if not first.error else f"first round: {first.error}"
        for c in conditions:
            e = exp.get("keqe" if c == "bm25_keqe" else "csqe")
            if err or e is None:
                results[c].append(QueryResult(q, [], [], None, error=err or "no expansion"))
                records[c].append({"query_id": q, "error": err})
                continue
            if c.startswith("bm25_"):
                r2 = bm25.search(q, e["expanded_query"], depth)
                used = None
            else:
                r2, used = search_averaged(dense, q, queries[q], e["keqe"] + e["key_sentences"], depth,
                                           ccfg["dense_expansion_prefix"])
            lat = None if r2.latency_ms is None or first.latency_ms is None else \
                round(first.latency_ms + 1000.0 * e["llm_seconds"] + r2.latency_ms, 4)
            results[c].append(QueryResult(q, r2.doc_ids, r2.scores, lat, r2.error))
            records[c].append({"query_id": q, "query": queries[q], "first_round_doc_ids": first.doc_ids,
                               "docs_truncated": [trunc_cache[d][1] for d in first.doc_ids],
                               "keqe": e["keqe"], "extract_raw": e.get("extract_raw", []),
                               "key_sentences": e["key_sentences"], "expanded_query": e["expanded_query"],
                               "dense_expansions_used": used, "llm_calls": e["calls"],
                               "time_ms": {"first_round": first.latency_ms, "llm": round(1000.0 * e["llm_seconds"], 1),
                                           "second_round": r2.latency_ms}, "error": r2.error})
        if i % 5 == 0 or i == len(ids):
            el = time.perf_counter() - t_start
            print(f"  {i}/{len(ids)} queries | {el / 60:.1f} min | ETA {el / i * (len(ids) - i) / 60:.1f} min | "
                  f"LLM calls generated {expander.calls_generated}, cached {expander.calls_cached}", flush=True)

    llm_info = expander.llm.describe() if expander.llm is not None and hasattr(expander.llm, "describe") else llm_identity
    summaries = {}
    for c in conditions:
        name = f"{c}_s{seed}" + (f"_{tag}" if tag else "")
        run_path = stage / f"{name}_results.jsonl"
        write_run(results[c], run_path)
        with open(stage / f"{name}_expansions.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for r in records[c]:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        ok = [r for r in records[c] if not r.get("error")]
        meta = {
            "method": name, "condition": c, "seed": seed, "query_set": queries_name, "n_queries": len(ids),
            "depth": depth, "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "corpus_version": json.loads((processed / "manifest.json").read_text(encoding="utf-8"))["corpus_version"]
            if (processed / "manifest.json").exists() else None,
            "method_description": {
                "bm25_keqe": "BM25 with [q]*5 + 5 LLM passages (KEQE)",
                "bm25_csqe": "BM25 with [q]*2 + 2 LLM passages + 2 key-sentence strings (CSQE)",
                "e5_csqe": "E5 with mean(query emb, embeddings of the 2 passages and 2 key-sentence strings)"}[c],
            "config": {"csqe": ccfg, "bm25": bcfg, **({"dense": cfg["dense"]} if c == "e5_csqe" else {})},
            "prompts": {"file": ccfg["prompts"], "sha": prompts.sha(), "approved": prompts.approved},
            "example": {"file": ccfg["example"], "query_id": example.get("query_id"), "sha": _sha(example),
                        "approved": example.get("approved")},
            "llm": llm_info, "llm_cache": str(cache.path), "llm_calls_generated_this_run": expander.calls_generated,
            "llm_calls_from_cache_this_run": expander.calls_cached,
            "llm_seconds_per_query": _stats([r["time_ms"]["llm"] / 1000.0 for r in ok]),
            "expansion_stats": {
                "queries_ok": len(ok),
                "csqe_answers_without_quoted_sentence": sum(s == "" for r in ok for s in r["key_sentences"]),
                "key_sentence_chars": _stats([len(s) for r in ok for s in r["key_sentences"]]),
                "keqe_passage_chars": _stats([len(p) for r in ok for p in r["keqe"]]),
                "expanded_query_chars": _stats([len(r["expanded_query"]) for r in ok]),
                "prompt_docs_truncated": sum(sum(r["docs_truncated"]) for r in ok)},
            "first_round_check": {"baseline_run": baseline_run.as_posix() if baseline else None,
                                  "queries_compared": sum(q in baseline for q in ids),
                                  "top_k_mismatch": first_round_mismatch},
            "hardware": hardware_info(),
            "latency_definition": "BM25 first round + LLM generation (recorded at generation time) + second retrieval",
            "latency": summarize_latency([r.latency_ms for r in results[c]], cfg["evaluation"]["latency_warmup_queries"]),
            "failed_queries": [r.query_id for r in results[c] if r.error],
        }
        if c == "e5_csqe" and dense is not None:
            meta["dense"] = dense.describe()
        write_json(meta, stage / f"{name}_run_meta.json")
        summaries[name] = evaluate_and_save(run_path, ids, "original", cfg, processed,
                                            stage / f"{name}_eval_{queries_name}_original", queries_name)
        print_summary(name, summaries[name], cfg["evaluation"]["metrics"])
        print(f"-> {run_path}")
    if first_round_mismatch:
        print(f"WARNING: BM25 top-{k0} differs from {baseline_run} for {len(first_round_mismatch)} queries", flush=True)
    return summaries


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/rq1.yaml")
    ap.add_argument("--queries", default="smoke", choices=QUERY_SETS)
    ap.add_argument("--seed", type=int, required=True, help="sampling seed (1, 2 or 3)")
    ap.add_argument("--conditions", nargs="+", help=f"subset of {CONDITIONS} (default: csqe.conditions)")
    ap.add_argument("--cache-dir", help="LLM cache directory (default: csqe.cache_dir); use Google Drive on Colab")
    ap.add_argument("--final", action="store_true", help="allow the test split (frozen configuration only)")
    ap.add_argument("--tag", default="", help="suffix for output names")
    args = ap.parse_args()

    cfg = load_config(args.config, ROOT)
    cache_dir = Path(args.cache_dir) if args.cache_dir else ROOT / cfg["csqe"]["cache_dir"]
    try:
        run(cfg, args.queries, args.seed, args.conditions or cfg["csqe"]["conditions"], cache_dir, final=args.final,
            tag=args.tag)
    except NotApprovedError as e:
        sys.exit(f"DỪNG: {e}")
    except RuntimeError as e:
        sys.exit(f"DỪNG: {e}")


if __name__ == "__main__":
    main()
