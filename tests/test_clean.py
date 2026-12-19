import sys
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.clean import CleaningConfig, TextCleaner  # noqa: E402
from src.preprocessing.utils import load_config  # noqa: E402


@pytest.fixture(scope="module")
def cleaner():
    cfg = load_config("configs/rq1.yaml", ROOT)
    return TextCleaner(CleaningConfig.from_dict(cfg["cleaning"]))


def rules(events):
    return [e["rule"] for e in events]


def test_html_entities(cleaner):
    assert cleaner("Pepsinogen I &gt; 70 ng/mL") == "Pepsinogen I > 70 ng/mL"
    assert cleaner("độ lọc &lt=60ml/phút") == "độ lọc <=60ml/phút"
    assert cleaner("độ chính xác &gt: 90%") == "độ chính xác >: 90%"
    assert cleaner("R&D và A & B") == "R&D và A & B"  # not an entity


def test_char_map(cleaner):
    out, ev = cleaner.clean("Ðốt lạnh, thƣờng gặp, ß-2 microglobulin, gãy 1⁄3 xương")
    assert out == "Đốt lạnh, thường gặp, β-2 microglobulin, gãy 1/3 xương"
    assert rules(ev).count("char_map") == 4


def test_orphan_combining_mark(cleaner):
    out, ev = cleaner.clean("huyết áp thấp.\u0323 Ngoài ra")
    assert out == "huyết áp thấp. Ngoài ra"
    assert "orphan_combining_mark" in rules(ev)
    # a decomposed Vietnamese letter is composed by NFC, not removed
    assert cleaner(unicodedata.normalize("NFD", "bệnh")) == "bệnh"


def test_glued_sentences_split(cleaner):
    assert cleaner("bao gồm:Đốt lạnh") == "bao gồm: Đốt lạnh"
    assert cleaner("làm IVF?Chào chị") == "làm IVF? Chào chị"
    assert cleaner("11 mmol/L.Xét nghiệm") == "11 mmol/L. Xét nghiệm"
    assert cleaner("virus cúm B.Hiện nay") == "virus cúm B. Hiện nay"
    assert cleaner("Chào Bạn!Dấu hiệu") == "Chào Bạn! Dấu hiệu"
    assert cleaner("ng/ml.♦ CA 19-9") == "ng/ml.♦ CA 19-9"  # next char not a letter


def test_glued_sentences_not_split(cleaner):
    for text in ["Nhờ PGS.TS Trần", "tại TP.HCM khi", "Tp.HCM", "TP.Cao Lãnh",
                 "vi khuẩn H.Pylori nên", "nạo V.A bị", "ký hiệu I.V hoặc I.M tiêm",
                 "vaccine tả M.Orcvax tại", "có E.Coli kháng", "thở (F.O.T).",
                 "giá trị 2.5 mg", "lúc 10:30 sáng", "dùng... nhưng", "ví dụ.vậy"]:
        assert cleaner(text) == text, text


def test_exception_is_logged(cleaner):
    _, ev = cleaner.clean("tại TP.HCM khi")
    assert rules(ev) == ["glued_sentence_skipped_exception"]


def test_idempotent(cleaner):
    text = "&gt; Ðốt thƣờng.\u0323 B.Hiện nay tại TP.HCM"
    once = cleaner(text)
    assert cleaner(once) == once


def test_rules_can_be_disabled():
    c = TextCleaner(CleaningConfig(html_unescape=False, char_map={}, remove_orphan_combining_marks=False, split_glued_sentences=False))
    assert c("a &gt; b.Ðốt") == "a &gt; b.Ðốt"
