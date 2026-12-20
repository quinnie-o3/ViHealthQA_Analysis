"""Text helpers of CSQE, kept identical in behaviour to the official code
(github.com/Yibin-Lei/CSQE, csqe.py) except where Vietnamese requires a change.

* truncate_words   – the official code keeps the first 128 spaCy (English) tokens of
                     each retrieved document; for Vietnamese we keep the first 128
                     underthesea words (tokens with at least one letter/digit), cutting
                     the original string so spacing and punctuation are preserved.
                     Same algorithm as scripts/select_csqe_example_candidates.py.
* extract_key_sentences – regex r'"([^"]*)"' over the LLM answer; the sentences of one
                     answer are joined with a space (official code).
* compose_expanded_query – [q] * n_repeat + expansions, joined with "\n", lower-cased
                     (official code: n_repeat = number of KEQE generations).
"""

from __future__ import annotations

import re

_HAS_WORD = re.compile(r"\w")
_KEY_SENTENCE = re.compile(r'"([^"]*)"')


def truncate_words(text: str, max_words: int = 128, segment=None) -> tuple[str, bool]:
    """First ``max_words`` words of ``text`` (underthesea segmentation). Returns (text, was_cut)."""
    if segment is None:
        from underthesea import word_tokenize as segment  # heavy import, only when needed
    pos, count = 0, 0
    for tok in segment(text):
        i = text.find(tok, pos)
        if i < 0:  # segmenter changed the characters: keep what we have so far
            break
        pos = i + len(tok)
        if _HAS_WORD.search(tok):
            count += 1
            if count > max_words:
                return text[:i].rstrip(), True
    return text, False


def extract_key_sentences(response: str) -> str:
    """All substrings in straight double quotes, joined with a space (official CSQE)."""
    return " ".join(_KEY_SENTENCE.findall(response))


def compose_expanded_query(query: str, keqe: list[str], key_sentences: list[str] | None = None,
                           n_repeat: int | None = None, lowercase: bool = True) -> str:
    """Expanded lexical query of the official code:
    KEQE: [q]*len(keqe) + keqe;   CSQE: [q]*len(keqe) + keqe + key-sentence strings."""
    n_repeat = len(keqe) if n_repeat is None else n_repeat
    parts = [query] * n_repeat + list(keqe) + list(key_sentences or [])
    text = "\n".join(parts)
    return text.lower() if lowercase else text
