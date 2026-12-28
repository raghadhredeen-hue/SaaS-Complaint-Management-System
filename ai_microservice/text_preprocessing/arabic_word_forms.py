"""The forms a normalized Arabic word can take with common proclitics (و ف ب ك ل ال ...): one definition.

`word_forms("بالفاتوره")` gives {"بالفاتوره", "فاتوره", "الفاتوره", ...}, so a
department word or an urgency indicator matches whatever proclitic precedes it.
The trigger keyword rule uses the same proclitic list in its pattern.
"""

ARABIC_PROCLITICS = ("وال", "بال", "فال", "كال", "لل", "ال", "و", "ف", "ب", "ك", "ل")
ARABIC_PROCLITICS_PATTERN = r"(?:[وف]?[بكل]?(?:ال)?|لل)?"


def word_forms(normalized_word: str) -> set[str]:
    forms = {normalized_word}
    for proclitic in ARABIC_PROCLITICS:
        if normalized_word.startswith(proclitic) and len(normalized_word) - len(proclitic) >= 2:
            forms.add(normalized_word[len(proclitic):])
    return forms


def word_forms_of_text(normalized_text: str) -> set[str]:
    forms: set[str] = set()
    for word in normalized_text.split():
        forms |= word_forms(word)
    return forms
