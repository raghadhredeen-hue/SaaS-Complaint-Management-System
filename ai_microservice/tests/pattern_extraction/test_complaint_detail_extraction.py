"""FR-40: the dates, amounts and numbers a complaint mentions, by fixed rules, each as the customer wrote it."""

from ai_microservice.pattern_extraction.complaint_detail_extraction import extract_complaint_details


def _found(title: str, description: str) -> list[tuple[str, str]]:
    return [(detail.detail_kind, detail.detail_text) for detail in extract_complaint_details(title, description)]


def test_dates_in_the_three_agreed_forms() -> None:
    found = _found("شكوى", "زرت الفرع في 2026/12/09 ثم في 9-12-2026 وأخيرا في ٩/١٢/٢٠٢٦ ولم يحل شيء")

    assert found == [("date", "2026/12/09"), ("date", "9-12-2026"), ("date", "٩/١٢/٢٠٢٦")]


def test_a_date_with_dots_and_a_sentence_ending_after_it() -> None:
    assert _found("شكوى", "انقطعت الخدمة يوم 15.11.2026.") == [("date", "15.11.2026")]


def test_amounts_with_each_agreed_currency_after_the_number() -> None:
    found = _found("خصم مبلغ", "خصموا 150000 ليرة ثم 25 دولار ثم 40 يورو ثم 3000 ل.س ثم 12 $")

    assert found == [
        ("amount", "150000 ليرة"), ("amount", "25 دولار"), ("amount", "40 يورو"), ("amount", "3000 ل.س"), ("amount", "12 $"),
    ]


def test_amounts_with_the_currency_before_the_number_and_with_separators() -> None:
    found = _found("شكوى", "الفاتورة $25 والقسط دولار 1,500 والرسوم ٥٠ دولارات والباقي 12.5 ليرات")

    assert found == [("amount", "$25"), ("amount", "دولار 1,500"), ("amount", "٥٠ دولارات"), ("amount", "12.5 ليرات")]


def test_numbers_of_five_digits_or_more_in_latin_arabic_indic_and_persian_digits() -> None:
    found = _found("رقم الطلب 4567891", "رقم الحساب ١٢٣٤٥٦ والهاتف 0933123456 والعقد ۷۸۹۰۱۲")

    assert found == [("number", "4567891"), ("number", "١٢٣٤٥٦"), ("number", "0933123456"), ("number", "۷۸۹۰۱۲")]


def test_short_numbers_are_not_details() -> None:
    assert _found("شكوى", "انتظرت 3 ساعات في الطابق 12 والغرفة 1234") == []


def test_the_number_of_an_amount_is_not_counted_again_as_a_number() -> None:
    assert _found("شكوى", "خصموا 150000 ليرة من الحساب 987654") == [("amount", "150000 ليرة"), ("number", "987654")]


def test_a_date_is_not_counted_again_as_a_number() -> None:
    assert _found("شكوى", "الموعد 2026/12/09") == [("date", "2026/12/09")]


def test_the_same_detail_twice_is_kept_once_in_order_of_appearance() -> None:
    found = _found("الطلب 4567891", "ما زال الطلب 4567891 معلقا منذ 1/12/2026 والطلب 4567891 لم يتحرك")

    assert found == [("number", "4567891"), ("date", "1/12/2026")]


def test_text_without_dates_amounts_or_numbers_gives_an_empty_list() -> None:
    assert _found("انقطاع الانترنت", "الخدمة منقطعة منذ يومين ولم يرد أحد") == []


def test_an_impossible_date_is_not_a_date() -> None:
    assert _found("شكوى", "التاريخ 45/13/2026 خاطئ وكذلك 2026/13/40") == []


def test_mixed_separators_are_not_a_date() -> None:
    assert _found("شكوى", "الرمز 9-12/2026") == []


def test_a_currency_inside_a_longer_word_is_not_an_amount() -> None:
    assert _found("شكوى", "اتصلت 25 دولارية") == []


def test_title_details_come_before_description_details() -> None:
    assert _found("الحساب 1234567", "خصموا 20 دولار") == [("number", "1234567"), ("amount", "20 دولار")]


def test_an_arabic_letter_joined_before_the_number_still_counts() -> None:
    """«ب» (with) and «و» (and) are often written joined to the number that follows them."""
    found = _found("شكوى", "دفعت ب150000 ليرة والطلب و4567891 بتاريخ ب9/12/2026")

    assert found == [("amount", "150000 ليرة"), ("number", "4567891"), ("date", "9/12/2026")]


def test_a_latin_code_is_not_a_number() -> None:
    assert _found("شكوى", "الرمز AB12345 لا يعمل") == []


def test_the_accusative_spelling_of_dollar_is_an_amount() -> None:
    assert _found("شكوى", "خصموا 50 دولاراً و30 دولارًا") == [("amount", "50 دولاراً"), ("amount", "30 دولارًا")]
