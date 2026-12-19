"""Statistical comparison of retrieval methods on per-query scores.

* ``bootstrap_ci``            percentile bootstrap confidence interval of the mean.
* ``paired_permutation_test`` two-sided paired randomization test (random sign
                              flips of the per-query differences) for the mean difference.
* ``holm``                    Holm–Bonferroni adjustment for several comparisons.

All functions are deterministic for a given seed.
"""

from __future__ import annotations

import numpy as np


def bootstrap_ci(values, n_resamples: int = 10000, alpha: float = 0.05, seed: int = 42) -> tuple[float, float]:
    x = np.asarray(values, dtype=float)
    if x.size == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    means = np.empty(n_resamples)
    for start in range(0, n_resamples, 1000):  # chunked to bound memory
        stop = min(start + 1000, n_resamples)
        idx = rng.integers(0, x.size, size=(stop - start, x.size))
        means[start:stop] = x[idx].mean(axis=1)
    lo, hi = np.percentile(means, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(lo), float(hi)


def paired_permutation_test(a, b, n_resamples: int = 10000, seed: int = 42) -> dict:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.shape != b.shape:
        raise ValueError("paired test needs the same queries in the same order")
    d = a - b
    observed = float(d.mean()) if d.size else 0.0
    if d.size == 0 or not np.any(d):
        return {"mean_a": float(a.mean()) if a.size else float("nan"), "mean_b": float(b.mean()) if b.size else float("nan"),
                "mean_diff": observed, "p_value": 1.0, "n": int(d.size), "n_resamples": n_resamples}
    rng = np.random.default_rng(seed)
    extreme = 0
    for start in range(0, n_resamples, 1000):
        stop = min(start + 1000, n_resamples)
        signs = rng.choice((-1.0, 1.0), size=(stop - start, d.size))
        extreme += int(np.sum(np.abs((signs * d).mean(axis=1)) >= abs(observed) - 1e-12))
    p = (extreme + 1) / (n_resamples + 1)  # add-one: never exactly 0
    return {"mean_a": float(a.mean()), "mean_b": float(b.mean()), "mean_diff": observed,
            "p_value": float(p), "n": int(d.size), "n_resamples": n_resamples}


def holm(p_values: dict[str, float]) -> dict[str, float]:
    """Holm–Bonferroni adjusted p-values (monotone, capped at 1)."""
    items = sorted(p_values.items(), key=lambda kv: kv[1])
    m, running, out = len(items), 0.0, {}
    for i, (key, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[key] = running
    return out
