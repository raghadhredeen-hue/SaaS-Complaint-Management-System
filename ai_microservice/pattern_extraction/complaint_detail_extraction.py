"""`extract_complaint_details`: the dates, amounts and numbers a complaint mentions (FR-40).

Fixed rules, no model. The title and the description are read as the customer wrote them,
not normalized: normalization removes `/`, `.` and `$`, which these rules need. Digits may be
Latin, Arabic-Indic (٠-٩) or Persian (۰-۹), and each detail keeps the customer's own writing.

- An amount is a number next to a currency, before or after it: ليرة (ليره، ليرات)، ل.س،
  دولار (دولارات، دولاراً)، $، يورو. The number may have separators: 1,500 or 12.5.
- A date is three parts with the same separator (/ - .): year first (2026/12/09) or year last
  (9-12-2026, two or four digits), and a real day and month.
- A number is a run of five digits or more (an account, an order, a phone number).

An Arabic letter written joined before a number («ب150000 ليرة», «و4567891») does not hide it;
a Latin letter does (a code such as AB12345 is not a number).

Amounts are taken first, then dates, then numbers, so one piece of text is one detail only
(the 150000 of «150000 ليرة» is not also a number). The same detail twice is kept once, and
the details come in the order they appear, the title before the description. Products wait for
the tenant's catalog (FR-41).
"""

import re

from message_broker import ExtractedComplaintDetail, ExtractedComplaintDetailKind

_DIGIT = "[0-9٠-٩۰-۹]"
_NUMBER_SEPARATOR = "[.,٫٬]"
_SEPARATED_NUMBER = f"{_DIGIT}+(?:{_NUMBER_SEPARATOR}{_DIGIT}+)*"
_CURRENCY = r"(?:لير(?:ة|ه|ات)|ل\s?\.\s?س\.?|دولار(?:ات|اً|ًا)?|يورو|\$)"
# Before a number: no digit, Latin letter or separator (inside a number, or a code like AB12345);
# an Arabic letter may be joined to it.
_NOT_INSIDE_A_NUMBER_BEFORE = r"(?<![0-9٠-٩۰-۹A-Za-z_.,٫٬/\-])"
_NOT_INSIDE_A_NUMBER_AFTER = rf"(?!\w|{_NUMBER_SEPARATOR}{_DIGIT})"

_AMOUNT = re.compile(
    rf"{_NOT_INSIDE_A_NUMBER_BEFORE}{_SEPARATED_NUMBER}\s*{_CURRENCY}(?!\w)"
    rf"|(?<!\w){_CURRENCY}\s*{_SEPARATED_NUMBER}{_NOT_INSIDE_A_NUMBER_AFTER}"
)
_DATE = re.compile(
    rf"{_NOT_INSIDE_A_NUMBER_BEFORE}(?P<first>{_DIGIT}{{1,4}})(?P<separator>[/.\-])(?P<second>{_DIGIT}{{1,2}})"
    rf"(?P=separator)(?P<third>{_DIGIT}{{1,4}})(?!\w|[/.\-]{_DIGIT})"
)
_NUMBER = re.compile(rf"{_NOT_INSIDE_A_NUMBER_BEFORE}{_DIGIT}{{5,}}{_NOT_INSIDE_A_NUMBER_AFTER}")
_WHITESPACE = re.compile(r"\s+")
_TO_LATIN_DIGITS = str.maketrans(
    {**{chr(0x0660 + digit): str(digit) for digit in range(10)}, **{chr(0x06F0 + digit): str(digit) for digit in range(10)}}
)


def extract_complaint_details(complaint_title: str, complaint_description: str) -> list[ExtractedComplaintDetail]:
    text = f"{complaint_title}\n{complaint_description}"
    details: list[ExtractedComplaintDetail] = []
    for start, end, kind in complaint_detail_spans(text):
        detail = ExtractedComplaintDetail(detail_kind=kind, detail_text=_WHITESPACE.sub(" ", text[start:end]))
        if detail not in details:
            details.append(detail)
    return details


def complaint_detail_spans(text: str) -> list[tuple[int, int, ExtractedComplaintDetailKind]]:
    """Where each detail is in `text` (start, end, kind), in order: the same rules serve the masking (D7)."""
    found: list[tuple[int, int, ExtractedComplaintDetailKind]] = []
    for kind, matches in (
        ("amount", _AMOUNT.finditer(text)),
        ("date", (match for match in _DATE.finditer(text) if _is_real_date(match))),
        ("number", _NUMBER.finditer(text)),
    ):
        for match in matches:
            if any(match.start() < end and start < match.end() for start, end, _ in found):
                continue
            found.append((match.start(), match.end(), kind))
    return sorted(found)


def _is_real_date(match: re.Match) -> bool:
    first, second, third = (match.group(part).translate(_TO_LATIN_DIGITS) for part in ("first", "second", "third"))
    if len(first) == 4:
        return len(third) <= 2 and 1 <= int(second) <= 12 and 1 <= int(third) <= 31
    if len(first) > 2 or len(third) not in (2, 4):
        return False
    day_or_month, month_or_day = int(first), int(second)
    return (1 <= day_or_month <= 31 and 1 <= month_or_day <= 12) or (1 <= day_or_month <= 12 and 1 <= month_or_day <= 31)
