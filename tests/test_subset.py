import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.subset import select_subset  # noqa: E402

IDS = [f"q_{i:05d}" for i in range(7010, 8003)]  # 993 ids, like the dev split


def test_size_unique_sorted_and_within_population():
    s = select_subset(IDS, 300, 42)
    assert len(s) == len(set(s)) == 300
    assert s == sorted(s) and set(s) <= set(IDS)


def test_deterministic_and_order_independent():
    assert select_subset(IDS, 300, 42) == select_subset(list(reversed(IDS)), 300, 42)


def test_seed_changes_selection():
    assert select_subset(IDS, 300, 42) != select_subset(IDS, 300, 43)


def test_regression_known_values():
    # fixed expectation: any change of the selection method must be deliberate
    assert select_subset(["a", "b", "c", "d", "e"], 2, 42) == ["a", "c"]
    assert select_subset(IDS, 3, 42) == ["q_07158", "q_07710", "q_07875"]


def test_too_large():
    with pytest.raises(ValueError):
        select_subset(IDS[:10], 11, 42)
