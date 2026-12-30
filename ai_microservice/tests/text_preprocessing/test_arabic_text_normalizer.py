import json
from pathlib import Path

import pytest

from ai_microservice.text_preprocessing.arabic_text_normalizer import normalize_arabic_text
from ai_microservice.text_preprocessing.arabic_word_forms import word_forms


@pytest.mark.parametrize(
    ("written", "normalized"),
    [
        ("إصابةٌ", "اصابه"),
        ("أُلغيَت الفاتورة!!", "الغيت الفاتوره"),
        ("رقم الطلب ٤٥٦٧", "رقم الطلب 4567"),
        ("مستشفـــى", "مستشفي"),
        ("سيئ جداااا", "سيئ جدا"),
        ("Internet  OUTAGE", "internet outage"),
    ],
)
def test_the_same_word_written_differently_looks_the_same(written, normalized) -> None:
    assert normalize_arabic_text(written) == normalized


SHARED_CASES = Path(__file__).resolve().parents[3] / "shared-test-cases" / "arabic_text_normalization.json"


@pytest.mark.parametrize(("written", "normalized"), json.loads(SHARED_CASES.read_text())["cases"])
def test_the_shared_cases_match_the_sql_copy_used_by_search(written, normalized) -> None:
    """The same pairs are checked against the SQL function in Core Service, so the two copies cannot drift apart."""
    assert normalize_arabic_text(written) == normalized


def test_proclitics_are_removed_but_short_words_are_kept() -> None:
    assert {"فاتوره", "الفاتوره"} <= word_forms("بالفاتوره")
    assert word_forms("بل") == {"بل"}
