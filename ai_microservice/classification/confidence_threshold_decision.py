"""`decide_department`: applies the tenant's confidence threshold to the classifier's scores (FR-12).

Below the threshold, or with no active department, the complaint is
Unclassified and goes to manual review rather than to a wrong department.
"""

from dataclasses import dataclass
from uuid import UUID

from ai_microservice.classification.department_classifier_protocol import DepartmentCandidateScores


@dataclass(frozen=True, slots=True)
class DepartmentDecision:
    suggested_department_id: UUID | None
    classification_confidence: float | None
    is_unclassified: bool


def decide_department(scores: DepartmentCandidateScores, classification_confidence_threshold: float) -> DepartmentDecision:
    if not scores.confidence_by_department_id:
        return DepartmentDecision(None, None, is_unclassified=True)
    best_department_id, best_confidence = max(scores.confidence_by_department_id.items(), key=lambda item: item[1])
    if best_confidence < classification_confidence_threshold:
        return DepartmentDecision(None, round(best_confidence, 4), is_unclassified=True)
    return DepartmentDecision(best_department_id, round(best_confidence, 4), is_unclassified=False)
