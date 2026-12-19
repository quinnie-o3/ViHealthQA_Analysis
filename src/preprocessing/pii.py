"""Heuristic detection of personal information (PII) in ViHealthQA.

Detection only: the text is never modified. Every finding is stored with a
MASKED match and masked context, plus character offsets so that a researcher
can inspect the original sample locally.

Detectors (regex heuristics, precision/recall not measured):
  phone_number           Vietnamese mobile/landline numbers and 1800/1900 hotlines
  email, url             e-mail addresses, web addresses
  id_number              stand-alone 9- or 12-digit numbers (CMND/CCCD format)
  insurance_card         health-insurance card format: 2 letters + 13 digits
  name_with_title        full name after a professional title (bác sĩ, ThS, PGS.TS ...)
  self_introduced_name   "tôi/em/mình/con/bé/cháu tên (là) X"
  full_name_pattern      common surname + 2-3 capitalized syllables elsewhere
  date_of_birth          "sinh (ngày) dd/mm/yyyy"
  birth_year             "sinh (năm) yyyy"
  street_address         "số nhà 12", "ngõ 5", "số 10 đường X" ...
  age_mention            "35 tuổi" (counted only, no examples)

Categories:
  organization_contact   phone numbers next to hotline / organization keywords
  professional_name      names of healthcare professionals
  personal_identifier    possible identifiers of askers/patients (names, numbers, contacts)
  quasi_identifier       birth year / date of birth / age / address fragments
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

UPPER_VI = "ÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴ"
U = "A-ZĐ" + UPPER_VI
L = "a-zđ" + UPPER_VI.lower()
WORD = rf"[{U}][{L}]+"

SURNAMES = (
    "Nguyễn Trần Lê Phạm Hoàng Huỳnh Phan Vũ Võ Đặng Bùi Đỗ Hồ Ngô Dương Lý Đinh Đào "
    "Trương Lâm Mai Tạ Trịnh Cao Lưu Lương Chu Đoàn Tô Hà Thái Kiều Vương Quách Từ La "
    "Lại Châu Tăng Thân Triệu Mạc Kim Khúc Hứa Tôn Nghiêm Âu Diệp Giang Phùng Quan Ông "
    "Bạch Lục Doãn Phí Lã Đàm Nông Viên Tống Hầu Trình Lò Mông Tiêu Khổng Thạch Ninh "
    "Đồng Lữ Đường Mẫn Kha"
).split()
SURNAME_RE = "(?:" + "|".join(sorted(set(SURNAMES), key=len, reverse=True)) + ")"
TITLE_RE = (
    r"(?:[Bb]ác sĩ|BS|ThS|TS|PGS|GS|Dr\.?|[Yy] tá|[Đđ]iều dưỡng|[Dd]ược sĩ)"
    r"(?:[\s.]+(?:BS|CKII|CKI|CK[12]|TS|ThS|[Bb]ác sĩ))*[\s.,]+"
)

ORG_CONTACT_DEFAULT = ["hotline", "tổng đài", "liên hệ", "số điện thoại", "đường dây nóng",
                       "bộ y tế", "vinmec", "vnvc", "bệnh viện", "phòng khám", "đặt lịch", "đặt hẹn"]


@dataclass
class PIIConfig:
    context_chars: int = 40
    max_examples_per_type: int = 10
    org_contact_keywords: list = field(default_factory=lambda: list(ORG_CONTACT_DEFAULT))
    org_contact_window: int = 60
    name_stoplist: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict | None) -> "PIIConfig":
        d = d or {}
        base = cls()
        return cls(
            context_chars=d.get("context_chars", base.context_chars),
            max_examples_per_type=d.get("max_examples_per_type", base.max_examples_per_type),
            org_contact_keywords=d.get("org_contact_keywords", base.org_contact_keywords),
            org_contact_window=d.get("org_contact_window", base.org_contact_window),
            name_stoplist=d.get("name_stoplist", []) or [],
        )


# ---------------------------------------------------------------- masking
def _mask_digits(s: str) -> str:
    seen = 0
    out = []
    for ch in s:
        if ch.isdigit():
            seen += 1
            out.append(ch if seen <= 3 else "x")
        else:
            out.append(ch)
    return "".join(out)


def _mask_name(s: str) -> str:
    return " ".join(w[0] + "." for w in s.split())


def _mask_year(s: str) -> str:
    return re.sub(r"(?<!\d)((?:19|20)\d)\d(?!\d)", r"\1x", s)


def _mask_email(s: str) -> str:
    user, _, domain = s.partition("@")
    return (user[:1] + "***@" + domain) if domain else "***"


MASKERS = {
    "phone_number": _mask_digits, "id_number": _mask_digits, "insurance_card": _mask_digits,
    "street_address": _mask_digits, "date_of_birth": _mask_digits, "birth_year": _mask_year,
    "email": _mask_email, "url": lambda s: (re.match(r"https?://|www\.", s).group(0) if re.match(r"https?://|www\.", s) else "") + "***",
    "name_with_title": _mask_name, "self_introduced_name": _mask_name, "full_name_pattern": _mask_name,
    "age_mention": lambda s: s,
}


# --------------------------------------------------------------- detector
class PIIDetector:
    def __init__(self, cfg: PIIConfig):
        self.cfg = cfg
        self.stop = set(cfg.name_stoplist)
        self.patterns = {
            "phone_number": re.compile(r"(?<![\d/.,])(?:\+?84|0)(?:[\s.\-]?\d){8,10}(?![\d/])|\b1[89]00[\s.]?\d{3,4}(?:[\s.]?\d{2,3})?\b"),
            "email": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
            "url": re.compile(r"https?://\S+|www\.\S+|(?<![@\w.-])[\w-]+\.(?:com|vn|org|net)(?:\.vn)?\b"),
            "id_number": re.compile(r"(?<![\d.,/])\d{9}(?:\d{3})?(?![\d.,/])"),
            "insurance_card": re.compile(r"\b[A-Z]{2}\d{13}\b"),
            "name_with_title": re.compile(rf"{TITLE_RE}({SURNAME_RE}(?:\s+{WORD}){{1,3}})"),
            "self_introduced_name": re.compile(rf"(?:[Tt]ôi|[Ee]m|[Mm]ình|[Cc]on|[Bb]é|[Cc]háu)\s+tên\s+(?:là\s+)?({WORD}(?:\s+{WORD}){{0,3}})"
                                               rf"|[Tt]ên\s+(?:tôi|em|mình|con|bé|cháu)\s+là\s+({WORD}(?:\s+{WORD}){{0,3}})"),
            "full_name_pattern": re.compile(rf"(?<![{L}{U}.])({SURNAME_RE}(?:\s+{WORD}){{2,3}})(?![{L}{U}])"),
            "date_of_birth": re.compile(r"(?i)sinh\s+(?:ngày\s+)?\d{1,2}[/.\-]\d{1,2}[/.\-](?:19|20)\d{2}"),
            "birth_year": re.compile(r"(?i)sinh\s+(?:năm\s+)?(?:19|20)\d{2}(?!\d)"),
            "street_address": re.compile(rf"(?i)\b(?:số nhà|ngõ|ngách|hẻm|kiệt)\s+\d+|\bsố\s+\d+[A-Za-z]?(?:/\d+)*\s+(?:đường|phố)\s+[{U}]"),
            "age_mention": re.compile(r"(?<!\d)\d{1,3}\s*tuổi"),
        }

    def _category(self, ptype: str, text: str, start: int) -> str:
        if ptype == "phone_number":
            before = text[max(0, start - self.cfg.org_contact_window):start].lower()
            if any(k in before for k in self.cfg.org_contact_keywords):
                return "organization_contact"
            return "personal_identifier"
        if ptype == "name_with_title":
            return "professional_name"
        if ptype in {"date_of_birth", "birth_year", "street_address", "age_mention"}:
            return "quasi_identifier"
        return "personal_identifier"

    def detect(self, text: str) -> list[dict]:
        found, titled_spans = [], []
        for ptype, rx in self.patterns.items():
            for m in rx.finditer(text):
                # name detectors report the captured name, others the whole match
                gi = next((i for i in range(1, (m.lastindex or 0) + 1) if m.group(i)), 0)
                s, e = m.span(gi)
                value = text[s:e]
                if ptype in {"name_with_title", "full_name_pattern"} and value in self.stop:
                    continue
                if ptype == "name_with_title":
                    titled_spans.append((s, e))
                if ptype == "full_name_pattern" and any(ts <= s < te for ts, te in titled_spans):
                    continue  # already reported with its title
                found.append({
                    "type": ptype,
                    "category": self._category(ptype, text, s),
                    "start": s, "end": e,
                    "masked_match": MASKERS[ptype](value),
                })
        self._add_masked_contexts(text, found)
        return found

    def _add_masked_contexts(self, text: str, found: list[dict]) -> None:
        """Context strings in which EVERY finding of the text is masked."""
        spans, last_end = [], -1
        for f in sorted(found, key=lambda f: (f["start"], -f["end"])):
            if f["type"] == "age_mention" or f["start"] < last_end:
                continue
            spans.append(f)
            last_end = f["end"]
        pieces, pos, new_pos = [], 0, {}
        out_len = 0
        for f in spans:
            pieces.append(text[pos:f["start"]])
            out_len += f["start"] - pos
            new_pos[id(f)] = (out_len, out_len + len(f["masked_match"]))
            pieces.append(f["masked_match"])
            out_len += len(f["masked_match"])
            pos = f["end"]
        pieces.append(text[pos:])
        masked_text = "".join(pieces)

        def to_masked(i: int) -> int:  # map an original offset to the masked text
            shift = 0
            for f in spans:
                if f["end"] <= i:
                    shift += len(f["masked_match"]) - (f["end"] - f["start"])
            return i + shift

        k = self.cfg.context_chars
        for f in found:
            s, e = new_pos.get(id(f), (to_masked(f["start"]), to_masked(f["end"])))
            ctx = masked_text[max(0, s - k): e + k]
            if f["category"] == "quasi_identifier":
                ctx = _mask_year(ctx)  # nearby years (e.g. relatives' birth years) as well
            f["masked_context"] = ctx
