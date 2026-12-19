"""Reproducible random subset selection.

Each id gets the key sha256(f"{seed}:{id}"); the ``size`` ids with the smallest
keys are selected. This is a uniform random sample without replacement that is
identical on every platform and every Python/NumPy version, and it does not
depend on the order of the input ids.
"""

from __future__ import annotations

import hashlib


def subset_key(seed: int, item_id: str) -> str:
    return hashlib.sha256(f"{seed}:{item_id}".encode("utf-8")).hexdigest()


def select_subset(ids: list[str], size: int, seed: int) -> list[str]:
    ids = list(dict.fromkeys(ids))
    if size > len(ids):
        raise ValueError(f"subset size {size} > population {len(ids)}")
    chosen = sorted(ids, key=lambda i: subset_key(seed, i))[:size]
    return sorted(chosen)
