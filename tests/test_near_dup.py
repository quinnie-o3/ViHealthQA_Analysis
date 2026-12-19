import sys
from itertools import combinations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.near_dup import (  # noqa: E402
    connected_components, diff_summary, shingle_matrix, similar_pairs, variant_class,
)

WORDS = {"anh", "chị", "bạn", "em", "cháu", "cô", "chú", "ông", "bà"}


def brute_jaccard(a, b, n=5):
    sa = {a.lower()[i:i + n] for i in range(max(1, len(a) - n + 1))}
    sb = {b.lower()[i:i + n] for i in range(max(1, len(b) - n + 1))}
    return len(sa & sb) / len(sa | sb)


def test_similar_pairs_matches_brute_force():
    texts = [
        "Chị nên tiêm vaccine sau 3 tháng.",
        "Anh nên tiêm vaccine sau 3 tháng.",
        "chị nên tiêm vaccine sau 3 tháng",
        "Uống nhiều nước và nghỉ ngơi.",
        "Uống nhiều nước, nghỉ ngơi hợp lý.",
    ]
    X, sizes = shingle_matrix(texts, 5)
    i, j, s = similar_pairs(X, sizes, 0.0, block=2)  # small block exercises chunking
    got = {(a, b): v for a, b, v in zip(i.tolist(), j.tolist(), s.tolist())}
    for a, b in combinations(range(len(texts)), 2):
        exp = brute_jaccard(texts[a], texts[b])
        if exp > 0:
            assert abs(got[(a, b)] - exp) < 1e-9
    i, j, _ = similar_pairs(X, sizes, 0.99)
    assert list(zip(i.tolist(), j.tolist())) == []


def test_variant_classes():
    a = "Hiện tại, Chính phủ chưa triển khai. Chị vui lòng liên hệ."
    assert variant_class(a, "Hiện tại chính phủ chưa triển khai, chị vui lòng liên hệ", WORDS) == "case_punct_only"
    assert variant_class(a, "Hiện tại, Chính phủ chưa triển khai. Anh/chị vui lòng liên hệ.", WORDS) == "addressee_only"
    assert variant_class("Nếu bị dị ứng kháng sinh thì chống chỉ định.",
                         "Nếu bị dị ứng hải sản thì chống chỉ định.", WORDS) == "other"
    assert variant_class("dạ dày 7,5 mg", "dạdày 7, 5 mg", WORDS) == "case_punct_only"


def test_diff_summary():
    n, preview = diff_summary("dị ứng kháng sinh nặng", "dị ứng hải sản nặng")
    assert n == 1 and preview == "[kháng sinh → hải sản]"


def test_connected_components():
    comps = connected_components(6, np.array([0, 1, 4]), np.array([1, 2, 5]))
    assert comps == [[0, 1, 2], [4, 5]]
