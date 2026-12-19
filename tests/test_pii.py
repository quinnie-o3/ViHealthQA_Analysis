import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing.pii import PIIConfig, PIIDetector  # noqa: E402
from src.preprocessing.utils import load_config  # noqa: E402


@pytest.fixture(scope="module")
def det():
    return PIIDetector(PIIConfig.from_dict(load_config("configs/rq1.yaml", ROOT).get("pii")))


def types(found):
    return sorted((f["type"], f["category"]) for f in found if f["type"] != "age_mention")


def test_org_hotline_vs_personal_phone(det):
    org = det.detect("Vui lòng liên hệ Hotline: 0899 648 761 để được tư vấn.")
    assert types(org) == [("phone_number", "organization_contact")]
    assert org[0]["masked_match"] == "089x xxx xxx"
    personal = det.detect("Con tôi bị sốt, nhà tôi ở xa, số của tôi 0912345678 nhé.")
    assert types(personal) == [("phone_number", "personal_identifier")]
    assert "0912345678" not in personal[0]["masked_context"]


def test_names(det):
    f = det.detect("Nhờ PGS.TS Trần Đắc Phu giải đáp giúp tôi.")
    assert types(f) == [("name_with_title", "professional_name")]
    assert f[0]["masked_match"] == "T. Đ. P."
    f = det.detect("Em tên Hoàng, năm nay 20 tuổi.")
    assert ("self_introduced_name", "personal_identifier") in types(f)
    assert "Hoàng" not in f[0]["masked_context"]


def test_full_name_pattern_and_stoplist(det):
    assert types(det.detect("Nguyễn Thị Kim Mai hỏi về bệnh.")) == [("full_name_pattern", "personal_identifier")]
    assert types(det.detect("Vaccine của AstraZeneca (Vương Quốc Anh) và TP. Hồ Chí Minh")) == []
    assert types(det.detect("Tôi ở Đồng Nai, đi Thái Lan")) == []  # 2-syllable places are not matched


def test_quasi_identifiers_are_masked(det):
    f = det.detect("Tôi sinh năm 1973, vợ 1980, tôi 48 tuổi.")
    assert ("birth_year", "quasi_identifier") in types(f)
    by = next(x for x in f if x["type"] == "birth_year")
    assert "1973" not in by["masked_context"] and "1980" not in by["masked_context"]
    assert any(x["type"] == "age_mention" for x in f)


def test_numbers_and_contacts(det):
    assert types(det.detect("CCCD 012345678901 của tôi")) == [("id_number", "personal_identifier")]
    assert types(det.detect("thẻ BHYT DN4010123456789")) == [("insurance_card", "personal_identifier")]
    assert types(det.detect("gửi email abc.xyz@gmail.com")) == [("email", "personal_identifier")]
    assert types(det.detect("liều 2,5 mg, 120/80 mmHg, năm 2021")) == []


def test_text_not_modified(det):
    text = "Em tên Hoàng, số 0912345678"
    before = str(text)
    det.detect(text)
    assert text == before
