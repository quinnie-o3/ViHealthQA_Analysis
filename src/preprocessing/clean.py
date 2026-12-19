"""Rule-based repair of encoding artifacts in ViHealthQA text.

Rules are applied in this order (each is configurable in configs/rq1.yaml):

1. html_unescape      – decode HTML character references (``&gt;``, ``&lt=`` …).
2. normalize          – NFC, remove invisible chars, collapse whitespace (normalize.py).
3. char_map           – replace look-alike / mis-encoded characters
                        (e.g. U+00D0 ``Ð`` -> U+0110 ``Đ``).
4. orphan_marks       – drop combining marks left without a base letter after NFC.
5. glued_sentences    – insert a space after ``. ? ! : ;`` when an upper-case
                        letter follows directly (line breaks lost while crawling),
                        except inside configured abbreviations (``PGS.TS``, ``TP.HCM`` …).

Every change is logged as an event so that it can be audited.
"""

from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import dataclass, field

from .normalize import normalize_text

CTX = 30  # characters of context kept in event logs


def _ctx(text: str, start: int, end: int) -> str:
    return text[max(0, start - CTX): end + CTX]


@dataclass
class CleaningConfig:
    html_unescape: bool = True
    char_map: dict = field(default_factory=dict)
    remove_orphan_combining_marks: bool = True
    split_glued_sentences: bool = True
    glued_punctuation: str = ".?!:;"
    glued_exceptions: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict | None) -> "CleaningConfig":
        d = d or {}
        g = d.get("split_glued_sentences", {}) or {}
        return cls(
            html_unescape=d.get("html_unescape", True),
            char_map=d.get("char_map", {}) or {},
            remove_orphan_combining_marks=d.get("remove_orphan_combining_marks", True),
            split_glued_sentences=g.get("enabled", True),
            glued_punctuation=g.get("punctuation", ".?!:;"),
            glued_exceptions=g.get("exceptions", []) or [],
        )


class TextCleaner:
    def __init__(self, cfg: CleaningConfig):
        self.cfg = cfg
        self._html_ref = re.compile(r"&(?:[A-Za-z][A-Za-z0-9]{1,30};?|#\d{1,7};?|#[xX][0-9a-fA-F]{1,6};?)")
        self._char_re = (
            re.compile("|".join(map(re.escape, cfg.char_map))) if cfg.char_map else None
        )
        self._glue_re = re.compile(f"[{re.escape(cfg.glued_punctuation)}](?=\\w)")
        self._exc_re = [re.compile(p) for p in cfg.glued_exceptions]

    # ------------------------------------------------------------------ rules
    def _html(self, t: str, ev: list) -> str:
        out, last = [], 0
        for m in self._html_ref.finditer(t):
            dec = html.unescape(m.group(0))
            if dec != m.group(0):
                ev.append({"rule": "html_unescape", "match": m.group(0), "replacement": dec, "context": _ctx(t, m.start(), m.end())})
                out.append(t[last:m.start()] + dec)
                last = m.end()
        return "".join(out) + t[last:]

    def _chars(self, t: str, ev: list) -> str:
        if not self._char_re:
            return t

        def rep(m):
            r = self.cfg.char_map[m.group(0)]
            ev.append({"rule": "char_map", "match": m.group(0), "replacement": r, "context": _ctx(t, m.start(), m.end())})
            return r

        return self._char_re.sub(rep, t)

    def _orphans(self, t: str, ev: list) -> str:
        out = []
        for i, ch in enumerate(t):
            if unicodedata.category(ch) == "Mn" and (i == 0 or not unicodedata.category(t[i - 1]).startswith("L")):
                ev.append({"rule": "orphan_combining_mark", "match": f"U+{ord(ch):04X}", "replacement": "", "context": _ctx(t, i, i + 1)})
                continue
            out.append(ch)
        return "".join(out)

    def _glued(self, t: str, ev: list) -> str:
        protected = [(m.start(), m.end()) for r in self._exc_re for m in r.finditer(t)]
        out, last = [], 0
        for m in self._glue_re.finditer(t):
            nxt = t[m.end()]
            if not nxt.isupper():
                continue
            if any(s <= m.start() < e for s, e in protected):
                tok_start = max(t.rfind(" ", 0, m.start()) + 1, 0)
                tok_end = t.find(" ", m.end())
                token = t[tok_start: tok_end if tok_end != -1 else len(t)].lstrip("(\"").rstrip(".,;:()\"")
                ev.append({"rule": "glued_sentence_skipped_exception", "match": token, "replacement": "", "context": _ctx(t, m.start(), m.end())})
                continue
            ev.append({"rule": "glued_sentence_split", "match": t[m.start():m.end() + 1], "replacement": m.group(0) + " " + nxt, "context": _ctx(t, m.start(), m.end())})
            out.append(t[last:m.end()] + " ")
            last = m.end()
        return "".join(out) + t[last:]

    # ------------------------------------------------------------------- API
    def clean(self, text: object) -> tuple[str, list[dict]]:
        ev: list[dict] = []
        t = "" if text is None else str(text)
        if self.cfg.html_unescape:
            t = self._html(t, ev)
        t = normalize_text(t)
        t = self._chars(t, ev)
        if self.cfg.remove_orphan_combining_marks:
            t = self._orphans(t, ev)
        if self.cfg.split_glued_sentences:
            t = self._glued(t, ev)
        return normalize_text(t), ev

    def __call__(self, text: object) -> str:
        return self.clean(text)[0]
