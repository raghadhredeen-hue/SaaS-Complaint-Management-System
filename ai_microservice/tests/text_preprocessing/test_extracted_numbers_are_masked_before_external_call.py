"""D7: the dates, amounts and numbers that pattern extraction finds never leave in the text sent to the sentiment provider."""

from ai_microservice.text_preprocessing.outbound_text_masking import mask_outbound_text


def test_each_extracted_detail_is_replaced_by_its_kind() -> None:
    masked = mask_outbound_text("خصموا 150000 ليرة من حسابي 4567891 يوم 2026/12/09 بدون سبب")

    assert masked == "خصموا [مبلغ] من حسابي [رقم] يوم [تاريخ] بدون سبب"


def test_arabic_indic_digits_and_a_joined_letter_are_masked_too() -> None:
    assert mask_outbound_text("رقم الهاتف ٠٩٣٣١٢٣٤٥٦ ودفعت ب٥٠ دولارات") == "رقم الهاتف [رقم] ودفعت ب[مبلغ]"


def test_text_without_details_and_short_numbers_stay_as_written() -> None:
    text = "تأخر الفني 3 أيام والخدمة مقطوعة!"

    assert mask_outbound_text(text) == text
