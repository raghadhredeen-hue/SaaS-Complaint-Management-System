"""`normalize_arabic_text`: the text normalization of the analysis (FR-11).

The classifier, the priority rules, the urgency indicators and the training
scripts all use it, so the same word always looks the same, whoever wrote it
and however. Complaint search (FR-20) applies the same rule inside PostgreSQL:
the `normalize_arabic_text` SQL function of every tenant database (Core Service
migration 0012). The two copies must stay identical: both are tested against
`shared-test-cases/arabic_text_normalization.json`; change them together. It:
- removes diacritics and the tatweel (ـ);
- unifies the alef forms (أ إ آ ٱ → ا), alef maqsura (ى → ي) and taa marbuta (ة → ه);
- turns Arabic-Indic and Persian digits into 0-9;
- lowercases Latin letters, shortens letters repeated 3+ times (جداااا → جدا);
- keeps letters and digits only, separated by single spaces.
"""

import re

_DIACRITICS = re.compile("[ً-ْٰـ]")
_CHARACTER_UNIFICATION = str.maketrans(
    {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه",
     **{chr(0x0660 + digit): str(digit) for digit in range(10)},
     **{chr(0x06F0 + digit): str(digit) for digit in range(10)}}
)
_REPEATED_LETTER = re.compile(r"(\w)\1{2,}")
_NOT_A_WORD_CHARACTER = re.compile(r"[^\w]+")


def normalize_arabic_text(text: str) -> str:
    text = _DIACRITICS.sub("", text).translate(_CHARACTER_UNIFICATION).lower()
    text = _REPEATED_LETTER.sub(r"\1", text)
    return " ".join(_NOT_A_WORD_CHARACTER.sub(" ", text).replace("_", " ").split())
