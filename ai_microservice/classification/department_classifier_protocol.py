"""`DepartmentClassifier`: scores each of the tenant's active departments for one complaint (FR-12).

Every classifier returns `DepartmentCandidateScores` for exactly the departments
it was given, so they can replace one another (LSP): today the description
overlap classifier; the fine-tuned AraBERT layer of each tenant later (D9).
"""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from message_broker import ActiveDepartmentSnapshot


@dataclass(frozen=True, slots=True)
class DepartmentCandidateScores:
    confidence_by_department_id: dict[UUID, float]
    classifier_model_version: str


class DepartmentClassifier(Protocol):
    def score_departments(
        self, normalized_complaint_text: str, active_departments: tuple[ActiveDepartmentSnapshot, ...]
    ) -> DepartmentCandidateScores: ...
