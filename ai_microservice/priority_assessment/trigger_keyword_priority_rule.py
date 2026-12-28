"""`TriggerKeywordPriorityRule`: a tenant keyword in the text forces its level (ADR-016).

When keywords of several levels appear, the most urgent level wins. Keywords
and text go through the same Arabic normalizer (FR-11) before matching, so
"إصابة" typed by the admin matches "اصابة" in the complaint.

A keyword matches as a whole word, optionally preceded by the common Arabic
proclitics (و، ف، ب، ك، ل، ال، وال، بال، لل ...). So "حريق" matches "الحريق"
and "بالحريق", but "نار" does not match "دينار".
"""

import re
from collections.abc import Callable
from uuid import UUID

from ai_microservice.priority_assessment.priority_level_selection_rule_protocol import PriorityAssessmentInput
from ai_microservice.text_preprocessing.arabic_word_forms import ARABIC_PROCLITICS_PATTERN


class TriggerKeywordPriorityRule:
    def __init__(self, normalize_arabic_text: Callable[[str], str]) -> None:
        self._normalize_arabic_text = normalize_arabic_text

    def select_priority_level(self, assessment_input: PriorityAssessmentInput) -> UUID | None:
        complaint_text = assessment_input.normalized_complaint_text  # normalized once, by the FR-11 step
        for level in assessment_input.levels_most_urgent_first():
            if any(self._occurs_in(keyword, complaint_text) for keyword in level.trigger_keywords):
                return level.priority_level_id
        return None

    def _occurs_in(self, keyword: str, complaint_text: str) -> bool:
        normalized_keyword = " ".join(self._normalize_arabic_text(keyword).split())
        if not normalized_keyword:
            return False
        pattern = rf"(?<!\w){ARABIC_PROCLITICS_PATTERN}{re.escape(normalized_keyword)}(?!\w)"
        return re.search(pattern, complaint_text) is not None
