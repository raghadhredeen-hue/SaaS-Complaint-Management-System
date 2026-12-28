"""`UrgencyScoreEstimator`: an urgency score from 0 to 1 from the urgency words found in the text (FR-13).

Each distinct indicator found raises the score as an independent signal:
score = 1 - Π(1 - weight). One strong word ("حريق") is enough to reach a high
level; several weak words add up without passing 1. The sentiment intensity
(D7), when the provider gave one, joins as one more signal of that weight.
"""

from collections.abc import Callable, Mapping

from ai_microservice.priority_assessment.arabic_urgency_lexicon import URGENCY_INDICATOR_WEIGHTS
from ai_microservice.text_preprocessing.arabic_word_forms import word_forms_of_text


class UrgencyScoreEstimator:
    def __init__(
        self,
        normalize_arabic_text: Callable[[str], str],
        indicator_weights: Mapping[str, float] = URGENCY_INDICATOR_WEIGHTS,
    ) -> None:
        self._weights_by_normalized_indicator = {
            normalize_arabic_text(indicator): weight for indicator, weight in indicator_weights.items()
        }

    def estimate_urgency_score(self, normalized_complaint_text: str, sentiment_intensity: float | None = None) -> float:
        forms_in_text = word_forms_of_text(normalized_complaint_text)
        remaining_calm = 1.0 if sentiment_intensity is None else 1.0 - sentiment_intensity
        for indicator, weight in self._weights_by_normalized_indicator.items():
            if indicator in forms_in_text:
                remaining_calm *= 1.0 - weight
        return round(1.0 - remaining_calm, 4)
