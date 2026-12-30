"""`DepartmentDescriptionSimilarityClassifier`: the classifier for a tenant without a trained model (D9, FR-12).

It compares the complaint's words with each department's names and
description, as the tenant admin wrote them. A department's confidence is its
share of all matched words, damped while fewer than `CONFIDENT_MATCH_COUNT`
of its words were found. It works from the tenant's first day with no
training; the fine-tuned AraBERT layer (D9) replaces it per tenant once that
tenant has labelled data, through the same `DepartmentClassifier` interface.
"""

from collections.abc import Callable

from message_broker import ActiveDepartmentSnapshot

from ai_microservice.classification.department_classifier_protocol import DepartmentCandidateScores
from ai_microservice.text_preprocessing.arabic_word_forms import word_forms, word_forms_of_text

CLASSIFIER_MODEL_VERSION = "department-description-similarity-1"
CONFIDENT_MATCH_COUNT = 2
_MINIMUM_WORD_LENGTH = 3


class DepartmentDescriptionSimilarityClassifier:
    def __init__(self, normalize_arabic_text: Callable[[str], str]) -> None:
        self._normalize_arabic_text = normalize_arabic_text

    def score_departments(
        self, normalized_complaint_text: str, active_departments: tuple[ActiveDepartmentSnapshot, ...]
    ) -> DepartmentCandidateScores:
        forms_in_complaint = word_forms_of_text(normalized_complaint_text)
        matches_by_department_id = {
            department.department_id: sum(
                1 for word in self._department_words(department) if word_forms(word) & forms_in_complaint
            )
            for department in active_departments
        }
        all_matches = sum(matches_by_department_id.values())
        return DepartmentCandidateScores(
            confidence_by_department_id={
                department_id: 0.0 if all_matches == 0
                else (matches / all_matches) * min(1.0, matches / CONFIDENT_MATCH_COUNT)
                for department_id, matches in matches_by_department_id.items()
            },
            classifier_model_version=CLASSIFIER_MODEL_VERSION,
        )

    def _department_words(self, department: ActiveDepartmentSnapshot) -> set[str]:
        text = " ".join(
            (department.department_name_ar, department.department_name_en, department.department_description)
        )
        return {word for word in self._normalize_arabic_text(text).split() if len(word) >= _MINIMUM_WORD_LENGTH}
