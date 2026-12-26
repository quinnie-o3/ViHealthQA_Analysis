"""KEQE and CSQE expansions (Lei et al., EACL 2024) with an LLM call cache.

Paper settings (Sec. 2–3, and official code csqe.py):
* KEQE: N = 5 sampled passages; expanded query = [q]*5 + 5 passages.
* CSQE: N = 2 KEQE passages + N = 2 corpus-originated answers (key sentences
  extracted from the BM25 top-10, one-shot prompt); expanded query =
  [q]*2 + 2 passages + 2 key-sentence strings (code: the query is repeated
  len(KEQE) times). Pieces joined with "\n" and lower-cased.
* temperature 1.0, max 1024 new tokens, documents cut to 128 words.
  (This project samples with Qwen's recommended values instead, see configs/rq1.yaml.)

Calls per query (``share_keqe=False``, default – generations of the two methods
are independent, as two separate runs of the official code would be):
    "keqe"          KEQE prompt, n = keqe_n        -> condition bm25_keqe
    "csqe_keqe"     KEQE prompt, n = csqe_keqe_n   -> CSQE conditions
    "csqe_extract"  CSQE prompt, n = csqe_extract_n
With ``share_keqe=True`` the CSQE conditions reuse the first csqe_keqe_n answers of "keqe".
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from .cache import LLMCache, cache_key, call_seed, messages_sha
from .prompts import PromptSet, csqe_messages, keqe_messages
from .text import compose_expanded_query, extract_key_sentences

KEQE_CONDITIONS = {"bm25_keqe"}
CSQE_CONDITIONS = {"bm25_csqe", "e5_csqe"}
CONDITIONS = ["bm25_keqe", "bm25_csqe", "e5_csqe"]


@dataclass
class ExpansionConfig:
    keqe_n: int = 5
    csqe_keqe_n: int = 2
    csqe_extract_n: int = 2
    temperature: float = 1.0
    top_p: float = 1.0
    max_new_tokens: int = 1024
    share_keqe: bool = False
    lowercase: bool = True
    top_k: int | None = None          # None = no top-k (paper); Qwen default = 20
    repetition_penalty: float = 1.0   # 1.0 = off (paper); Qwen default = 1.05

    @classmethod
    def from_cfg(cls, c: dict) -> "ExpansionConfig":
        return cls(c["keqe_n"], c["csqe_keqe_n"], c["csqe_extract_n"], c["temperature"], c["top_p"],
                   c["max_new_tokens"], c["share_keqe_generations"], c["lowercase_expanded_query"],
                   c.get("top_k"), c.get("repetition_penalty", 1.0))

    def sampling(self) -> dict:
        # same keys/values as before for the paper setting (top_k None, repetition_penalty 1.0),
        # so cache keys of earlier runs stay valid
        return {"temperature": self.temperature, "top_p": self.top_p, "top_k": self.top_k,
                "repetition_penalty": self.repetition_penalty, "max_new_tokens": self.max_new_tokens}


class Expander:
    def __init__(self, llm, cache: LLMCache, prompts: PromptSet, example: dict, cfg: ExpansionConfig, seed: int,
                 llm_identity: dict, load_llm=None):
        self.llm, self.cache, self.prompts, self.example, self.cfg, self.seed = llm, cache, prompts, example, cfg, seed
        self.llm_identity = llm_identity  # known without loading the model, so cache hits need no GPU
        self._load_llm = load_llm         # called once, on the first cache miss
        self.calls_generated = 0
        self.calls_cached = 0

    # ------------------------------------------------------------------ calls
    def _call(self, query_id: str, call: str, messages: list[dict], n: int) -> dict:
        params = self.cfg.sampling()
        key = cache_key(self.llm_identity, params, messages, n, self.seed, query_id, call)
        hit = self.cache.get(key)
        if hit is not None:
            self.calls_cached += 1
            return hit
        if self.llm is None:
            if self._load_llm is None:
                raise RuntimeError("cache miss and no LLM available")
            self.llm = self._load_llm()
        s = call_seed(self.seed, query_id, call)
        extra = {}
        if self.cfg.top_k is not None or self.cfg.repetition_penalty != 1.0:
            extra = {"top_k": self.cfg.top_k or 0, "repetition_penalty": self.cfg.repetition_penalty}
        g = self.llm.generate(messages, n=n, seed=s, temperature=self.cfg.temperature, top_p=self.cfg.top_p,
                              max_new_tokens=self.cfg.max_new_tokens, **extra)
        if len(g.texts) != n:
            raise RuntimeError(f"{query_id}/{call}: expected {n} generations, got {len(g.texts)}")
        rec = {"key": key, "query_id": query_id, "call": call, "seed": self.seed, "call_seed": s,
               "model": self.llm_identity, "params": params, "n": n, "messages_sha": messages_sha(messages),
               "responses": g.texts, "prompt_tokens": g.prompt_tokens, "completion_tokens": g.completion_tokens,
               "llm_seconds": g.seconds, "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        self.cache.put(rec)
        self.calls_generated += 1
        return rec

    # ------------------------------------------------------------- per query
    def expand(self, query_id: str, query: str, top_docs: list[str], conditions: list[str]) -> dict:
        """Expansions needed by ``conditions`` for one query. ``top_docs`` = truncated BM25 top-k texts."""
        c, out = self.cfg, {}
        need_keqe = bool(KEQE_CONDITIONS & set(conditions)) or (c.share_keqe and bool(CSQE_CONDITIONS & set(conditions)))
        keqe_rec = self._call(query_id, "keqe", keqe_messages(self.prompts, query), c.keqe_n) if need_keqe else None
        if KEQE_CONDITIONS & set(conditions):
            passages = keqe_rec["responses"]
            out["keqe"] = {"keqe": passages, "key_sentences": [], "llm_seconds": keqe_rec["llm_seconds"],
                           "calls": [keqe_rec["key"]],
                           "expanded_query": compose_expanded_query(query, passages, lowercase=c.lowercase)}
        if CSQE_CONDITIONS & set(conditions):
            if c.share_keqe:
                # time of the whole shared call (n = keqe_n) is charged, an upper bound
                kq, kq_secs, kq_keys = keqe_rec["responses"][: c.csqe_keqe_n], keqe_rec["llm_seconds"], [keqe_rec["key"]]
            else:
                r = self._call(query_id, "csqe_keqe", keqe_messages(self.prompts, query), c.csqe_keqe_n)
                kq, kq_secs, kq_keys = r["responses"], r["llm_seconds"], [r["key"]]
            ex = self._call(query_id, "csqe_extract", csqe_messages(self.prompts, query, top_docs, self.example),
                            c.csqe_extract_n)
            keys = [extract_key_sentences(t) for t in ex["responses"]]
            out["csqe"] = {"keqe": kq, "extract_raw": ex["responses"], "key_sentences": keys,
                           "llm_seconds": round(kq_secs + ex["llm_seconds"], 3), "calls": kq_keys + [ex["key"]],
                           "expanded_query": compose_expanded_query(query, kq, keys, lowercase=c.lowercase)}
        return out
