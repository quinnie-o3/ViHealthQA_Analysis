"""Append-only JSON-lines cache of every LLM call, so a run can be resumed after a
Colab disconnect and re-scored without a GPU.

One record per call:
    {"key", "query_id", "call", "seed", "call_seed", "model", "n", "params",
     "messages_sha", "responses": [...], "prompt_tokens", "completion_tokens": [...],
     "llm_seconds", "generated_at", "device"}

The key hashes everything that determines the output distribution (model, revision,
quantization, sampling parameters, exact messages, n, seed, query id, call name), so a
changed prompt or example can never silently reuse old generations.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def call_seed(seed: int, query_id: str, call: str) -> int:
    """Per-call seed independent of query order (same seed -> same call seed on any machine)."""
    return int(hashlib.sha256(f"{seed}:{query_id}:{call}".encode()).hexdigest()[:8], 16)


def messages_sha(messages: list[dict]) -> str:
    return hashlib.sha256(json.dumps(messages, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def cache_key(model_id: dict, params: dict, messages: list[dict], n: int, seed: int, query_id: str, call: str) -> str:
    payload = json.dumps([model_id, params, messages_sha(messages), n, seed, query_id, call], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:24]


class LLMCache:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.records: dict[str, dict] = {}
        if self.path.exists():
            with open(self.path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        r = json.loads(line)
                        self.records[r["key"]] = r  # last write wins

    def get(self, key: str) -> dict | None:
        return self.records.get(key)

    def put(self, record: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            f.flush()
        self.records[record["key"]] = record

    def __len__(self) -> int:
        return len(self.records)
