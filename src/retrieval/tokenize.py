"""Vietnamese tokenization for lexical retrieval.

``underthesea`` (default): word segmentation with underthesea.word_tokenize;
multi-syllable words are joined with "_" (e.g. "bệnh_nhân", "viêm_gan").
``syllable``: whitespace split (one token per syllable), kept for ablations.

Then, for both: lower-casing and removal of tokens that contain no letter or
digit (pure punctuation). Numbers ("2,5", "covid-19"), negation words and all
other words are kept – no stop-word removal, no stemming.
The same function is applied to documents and queries.
"""

from __future__ import annotations

import re

_HAS_WORD = re.compile(r"\w")


class VietnameseTokenizer:
    def __init__(self, kind: str = "underthesea", lowercase: bool = True, drop_punctuation: bool = True):
        if kind not in {"underthesea", "syllable"}:
            raise ValueError(f"unknown tokenizer '{kind}'")
        self.kind, self.lowercase, self.drop_punctuation = kind, lowercase, drop_punctuation
        if kind == "underthesea":
            from underthesea import word_tokenize  # imported lazily: heavy dependency

            self._segment = word_tokenize
        else:
            self._segment = str.split

    def __call__(self, text: str) -> list[str]:
        words = self._segment(text)
        tokens = [w.strip().replace(" ", "_") for w in words]
        if self.lowercase:
            tokens = [t.lower() for t in tokens]
        if self.drop_punctuation:
            tokens = [t for t in tokens if _HAS_WORD.search(t)]
        return [t for t in tokens if t]

    def describe(self) -> dict:
        info = {"kind": self.kind, "lowercase": self.lowercase, "drop_punctuation": self.drop_punctuation}
        if self.kind == "underthesea":
            import underthesea

            info["underthesea_version"] = underthesea.__version__
        return info
