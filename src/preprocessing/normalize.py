"""Minimal, meaning-preserving text normalization.

Only encoding-level noise is removed so that Vietnamese medical terms,
negation words, numbers, punctuation and letter case stay untouched:

1. Unicode NFC (Vietnamese diacritics can be stored precomposed or decomposed).
2. Remove invisible characters (zero-width space/joiners, BOM, soft hyphen).
3. Replace other control/format characters with a space.
4. Collapse runs of whitespace to a single space and strip both ends.

Lower-casing and word segmentation are NOT done here; they belong to the
retriever-specific tokenizers (e.g. BM25).
"""

from __future__ import annotations

import re
import unicodedata

_INVISIBLE = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u00ad]")
_WHITESPACE = re.compile(r"\s+")


def normalize_text(text: object) -> str:
    if text is None:
        return ""
    t = unicodedata.normalize("NFC", str(text))
    t = _INVISIBLE.sub("", t)
    t = "".join(
        ch if ch.isspace() or not unicodedata.category(ch).startswith("C") else " "
        for ch in t
    )
    return _WHITESPACE.sub(" ", t).strip()


def is_nfc(text: str) -> bool:
    return unicodedata.is_normalized("NFC", text)


def has_invisible(text: str) -> bool:
    return bool(_INVISIBLE.search(text))
