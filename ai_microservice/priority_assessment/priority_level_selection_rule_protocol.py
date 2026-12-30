"""The interface of a rule that picks one of the tenant's priority levels (FR-13, ADR-016).

Contract every rule keeps (LSP, checked by
`tests/priority_assessment/test_priority_level_selection_rules_honour_contract.py`):
- returns the id of one of `tenant_priority_levels`, or None when it does not apply;
- never raises just because it does not apply.
"""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from message_broker import PriorityLevelSnapshot


@dataclass(frozen=True, slots=True)
class PriorityAssessmentInput:
    normalized_complaint_text: str
    urgency_score: float | None  # None when the urgency indicators could not be computed
    tenant_priority_levels: tuple[PriorityLevelSnapshot, ...]
    complaint_type_priority_level_id: UUID | None = None  # D17: the level of the type the customer chose

    def levels_most_urgent_first(self) -> list[PriorityLevelSnapshot]:
        return sorted(self.tenant_priority_levels, key=lambda level: level.urgency_rank)


class PriorityLevelSelectionRule(Protocol):
    def select_priority_level(self, assessment_input: PriorityAssessmentInput) -> UUID | None: ...
