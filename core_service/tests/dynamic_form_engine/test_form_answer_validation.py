"""FR-09: each answer is checked by the rule of its field's type; every problem is reported at once, by field key."""

import pytest

from core_service.complaint_api.complaint_api_domain_errors import ComplaintFormAnswersInvalid
from core_service.dynamic_form_engine.complaint_form_version import ComplaintFormField, ComplaintFormFieldType as Type
from core_service.dynamic_form_engine.form_answer_validation import FIELD_TYPE_RULES, validated_form_answers

ACCOUNT = ComplaintFormField("account", Type.TEXT, "رقم الحساب", "Account number", True)
AMOUNT = ComplaintFormField("amount", Type.NUMBER, "المبلغ", "Amount", False)
DAY = ComplaintFormField("day", Type.DATE, "تاريخ الحادثة", "Incident date", False)
FIELDS = (ACCOUNT, AMOUNT, DAY)


def test_every_field_type_has_a_rule() -> None:
    assert set(FIELD_TYPE_RULES) == set(Type)


def test_valid_answers_are_stored_by_key_in_the_form_order() -> None:
    answers = validated_form_answers(FIELDS, {"day": "2026-11-20", "amount": "15000.50", "account": "  77-1234 "})

    assert answers == {"account": "77-1234", "amount": 15000.5, "day": "2026-11-20"}
    assert list(answers) == ["account", "amount", "day"]


@pytest.mark.parametrize(("sent", "stored"), [(12, 12), (12.0, 12), ("12", 12), ("-3.25", -3.25), (0.1, 0.1)])
def test_a_number_is_stored_as_a_number(sent, stored) -> None:
    assert validated_form_answers(FIELDS, {"account": "x", "amount": sent})["amount"] == stored


def test_empty_optional_answers_are_left_out() -> None:
    assert validated_form_answers(FIELDS, {"account": "x", "amount": "", "day": None}) == {"account": "x"}


def test_every_problem_is_reported_by_field_key() -> None:
    with pytest.raises(ComplaintFormAnswersInvalid) as raised:
        validated_form_answers(FIELDS, {"account": "   ", "amount": "خمسة", "day": "2026-02-30", "color": "أحمر"})

    assert raised.value.problems == {
        "account": "required", "amount": "not_a_number", "day": "not_a_date", "color": "unknown_field",
    }


@pytest.mark.parametrize(("field", "value", "reason"), [
    (ACCOUNT, 12, "not_text"), (ACCOUNT, "x" * 501, "too_long"), (AMOUNT, True, "not_a_number"),
    (AMOUNT, "nan", "not_a_number"), (AMOUNT, "Infinity", "not_a_number"), (DAY, 20261120, "not_a_date"),
    (DAY, "20/11/2026", "not_a_date"),
])
def test_a_value_of_the_wrong_kind_is_refused(field, value, reason) -> None:
    with pytest.raises(ComplaintFormAnswersInvalid) as raised:
        validated_form_answers((field,), {field.key: value})

    assert raised.value.problems == {field.key: reason}


def test_without_a_form_any_answer_is_unknown() -> None:
    assert validated_form_answers((), {}) == {}
    with pytest.raises(ComplaintFormAnswersInvalid):
        validated_form_answers((), {"account": "x"})
