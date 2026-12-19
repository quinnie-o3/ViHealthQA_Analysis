"""Latency measurement helpers and hardware description.

Protocol (identical for every method): queries are processed one at a time,
end-to-end latency is measured with ``time.perf_counter`` around the full
retrieval call (query encoding included for dense retrieval; both component
retrievals plus fusion for hybrid retrieval). The first ``warmup`` queries are
excluded from the latency statistics. Index building / document encoding time
is reported separately.
"""

from __future__ import annotations

import os
import platform
import time
from contextlib import contextmanager

import numpy as np


@contextmanager
def timer():
    """``with timer() as t: ...`` then ``t()`` returns elapsed milliseconds."""
    start = time.perf_counter()
    end = None

    def elapsed():
        return ((end if end is not None else time.perf_counter()) - start) * 1000.0

    try:
        yield elapsed
    finally:
        end = time.perf_counter()


def summarize_latency(latencies_ms: list[float | None], warmup: int = 0) -> dict:
    values = np.asarray([x for x in latencies_ms[warmup:] if x is not None], dtype=float)
    if values.size == 0:
        return {"n": 0}
    return {
        "n": int(values.size),
        "warmup_excluded": int(min(warmup, len(latencies_ms))),
        "mean_ms": round(float(values.mean()), 3),
        "median_ms": round(float(np.median(values)), 3),
        "p95_ms": round(float(np.percentile(values, 95)), 3),
        "min_ms": round(float(values.min()), 3),
        "max_ms": round(float(values.max()), 3),
    }


def hardware_info() -> dict:
    info = {
        "platform": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "cpu_count_logical": os.cpu_count(),
        "python": platform.python_version(),
    }
    try:
        import psutil

        info["cpu_count_physical"] = psutil.cpu_count(logical=False)
        info["ram_gb"] = round(psutil.virtual_memory().total / 2**30, 1)
    except ImportError:
        pass
    try:
        import torch

        info["torch"] = torch.__version__
        info["cuda_available"] = torch.cuda.is_available()
        if torch.cuda.is_available():
            info["gpu"] = torch.cuda.get_device_name(0)
    except ImportError:
        pass
    return info
