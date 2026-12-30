"""The customer's answers to the complaint form, checked by the version they were given with (FR-09, ADR-017).

One rule per field type (`FIELD_TYPE_RULES`): it reads the sent value and returns the value
stored in `complaints.form_answers`, or the reason it is refused. An empty value is no answer;
a required field without one is refused. Every problem is reported at once, by field key.
"""

from collections.abc import Callable, Mapping
from datetime import date
from decimal import Decimal, InvalidOperation

from core_service.complaint_api.complaint_api_domain_errors import ComplaintFormAnswersInvalid
from core_service.dynamic_form_engine.complaint_form_version import (
    MAXIMUM_TEXT_ANSWER_LENGTH,
    ComplaintFormField,
    ComplaintFormFieldType,
)

FormAnswer = str | int | float


class _Refused(Exception):
    def __init__(self, reason: str) -> None:
        self.reason = reason


def _text_answer(value: object) -> FormAnswer:
    if not isinstance(value, str):
        raise _Refused("not_text")
    if len(value) > MAXIMUM_TEXT_ANSWER_LENGTH:
        raise _Refused("too_long")
    return value


def _number_answer(value: object) -> FormAnswer:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise _Refused("not_a_number")
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation:
        raise _Refused("not_a_number") from None
    if not number.is_finite():
        raise _Refused("not_a_number")
    return int(number) if number == number.to_integral_value() else float(number)


def _date_answer(value: object) -> FormAnswer:
    if not isinstance(value, str):
        raise _Refused("not_a_date")
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise _Refused("not_a_date") from None


FIELD_TYPE_RULES: dict[ComplaintFormFieldType, Callable[[object], FormAnswer]] = {
    ComplaintFormFieldType.TEXT: _text_answer,
    ComplaintFormFieldType.NUMBER: _number_answer,
    ComplaintFormFieldType.DATE: _date_answer,
}


def _is_empty(value: object) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def validated_form_answers(
    fields: tuple[ComplaintFormField, ...], sent_answers: Mapping[str, object]
) -> dict[str, FormAnswer]:
    """The answers to store, keyed by field key, in the form's order; raises `ComplaintFormAnswersInvalid`."""
    problems: dict[str, str] = {
        key: "unknown_field" for key in sent_answers if all(field.key != key for field in fields)
    }
    answers: dict[str, FormAnswer] = {}
    for field in fields:
        value = sent_answers.get(field.key)
        if _is_empty(value):
            if field.is_required:
                problems[field.key] = "required"
            continue
        try:
            answers[field.key] = FIELD_TYPE_RULES[field.field_type](value.strip() if isinstance(value, str) else value)
        except _Refused as refused:
            problems[field.key] = refused.reason
    if problems:
        raise ComplaintFormAnswersInvalid(problems)
    return answers
