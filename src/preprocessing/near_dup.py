"""Near-duplicate detection (report only – nothing is merged or relabelled).

Similarity: exact Jaccard similarity between the sets of character n-grams
(default n = 5) of the lower-cased texts, computed for ALL pairs with a
blocked sparse matrix product (no approximation).

Each near-duplicate pair is also classified by what differs, because a high
Jaccard score does NOT imply the same medical content (templated answers often
differ only in the key fact, e.g. the allergen or the disease):

  case_punct_only   identical after lower-casing and removing punctuation/spaces
  addressee_only    identical after additionally collapsing forms of address
                    (anh, chị, bạn, em ...)
  other             any other difference: not shown to be equivalent; may be a small
                    wording change or a different medical fact
"""

from __future__ import annotations

import difflib
import re

import numpy as np
import scipy.sparse as sp

_PUNCT = re.compile(r"[^\w\s/]+")
_WS = re.compile(r"\s+")


def shingle_matrix(texts: list[str], n: int = 5) -> tuple[sp.csr_matrix, np.ndarray]:
    vocab: dict[str, int] = {}
    rows, cols = [], []
    for i, t in enumerate(texts):
        t = t.lower()
        grams = {t[j:j + n] for j in range(max(1, len(t) - n + 1))} if t else set()
        for g in grams:
            cols.append(vocab.setdefault(g, len(vocab)))
            rows.append(i)
    X = sp.csr_matrix((np.ones(len(rows), dtype=np.int32), (rows, cols)), shape=(len(texts), max(1, len(vocab))))
    return X, np.asarray(X.sum(axis=1)).ravel()


def similar_pairs(X: sp.csr_matrix, sizes: np.ndarray, min_jaccard: float, block: int = 500):
    """All pairs (i < j) with Jaccard >= min_jaccard, as three arrays."""
    XT = X.T.tocsr()
    out_i, out_j, out_s = [], [], []
    for s in range(0, X.shape[0], block):
        inter = (X[s:s + block] @ XT).toarray()
        union = sizes[s:s + block, None] + sizes[None, :] - inter
        jac = inter / np.maximum(union, 1)
        ii, jj = np.nonzero(jac >= min_jaccard)
        keep = (ii + s) < jj
        out_i.append(ii[keep] + s)
        out_j.append(jj[keep])
        out_s.append(jac[ii[keep], jj[keep]])
    if not out_i:
        return np.array([], int), np.array([], int), np.array([])
    return np.concatenate(out_i), np.concatenate(out_j), np.concatenate(out_s)


def _tokens(text: str) -> list[str]:
    return _WS.sub(" ", _PUNCT.sub(" ", text.lower())).split()


def _collapse_addressee(tokens: list[str], words: set[str]) -> list[str]:
    out = []
    for tok in tokens:
        parts = tok.split("/")
        tok = "<P>" if all(p in words for p in parts if p) and any(parts) else tok
        if tok == "<P>" and out and out[-1] == "<P>":
            continue
        out.append(tok)
    return out


def variant_class(a: str, b: str, addressee_words: set[str]) -> str:
    ta, tb = _tokens(a), _tokens(b)
    if "".join(ta).replace("/", "") == "".join(tb).replace("/", ""):
        return "case_punct_only"
    if _collapse_addressee(ta, addressee_words) == _collapse_addressee(tb, addressee_words):
        return "addressee_only"
    return "other"


def diff_summary(a: str, b: str, max_items: int = 3, width: int = 60) -> tuple[int, str]:
    """(number of changed word spans, short preview 'old → new; ...')."""
    wa, wb = a.split(), b.split()
    ops = [o for o in difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_opcodes() if o[0] != "equal"]
    items = [f"[{' '.join(wa[i1:i2])[:width]} → {' '.join(wb[j1:j2])[:width]}]" for _, i1, i2, j1, j2 in ops[:max_items]]
    more = f" (+{len(ops) - max_items} more)" if len(ops) > max_items else ""
    return len(ops), "; ".join(items) + more


def connected_components(n: int, pairs_i: np.ndarray, pairs_j: np.ndarray) -> list[list[int]]:
    """Clusters (size >= 2) of the graph whose edges are the given pairs."""
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j in zip(pairs_i.tolist(), pairs_j.tolist()):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)
    groups: dict[int, list[int]] = {}
    for x in range(n):
        groups.setdefault(find(x), []).append(x)
    return sorted((g for g in groups.values() if len(g) > 1), key=lambda g: (-len(g), g[0]))
