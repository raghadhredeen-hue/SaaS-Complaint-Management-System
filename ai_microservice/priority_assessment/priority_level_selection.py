"""`PriorityLevelSelector`: picks one of the tenant's priority levels (FR-13, ADR-016).

It asks its rules in order and keeps the first answer. When no rule applies,
or a rule fails, it returns the tenant's fallback level and marks the
assessment as failed, so Core Service flags the complaint for review.

A new way of choosing a level is a new rule class passed to the selector; the
selector itself does not change (OCP). It knows rules only through
`PriorityLevelSelectionRule` (DIP).
"""

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from ai_microservice.priority_assessment.priority_level_selection_rule_protocol import (
    PriorityAssessmentInput,
    PriorityLevelSelectionRule,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PriorityLevelSelection:
    priority_level_id: UUID
    priority_assessment_failed: bool


class PriorityLevelSelector:
    def __init__(self, selection_rules: Sequence[PriorityLevelSelectionRule]) -> None:
        self._selection_rules = tuple(selection_rules)

    def select_priority_level(self, assessment_input: PriorityAssessmentInput) -> PriorityLevelSelection:
        fallback_level_id = _fallback_level_id(assessment_input)
        try:
            for rule in self._selection_rules:
                chosen_level_id = rule.select_priority_level(assessment_input)
                if chosen_level_id is not None:
                    return PriorityLevelSelection(chosen_level_id, priority_assessment_failed=False)
        except Exception:  # FR-13: any failure of the assessment falls back, it never blocks the analysis
            logger.exception("Priority assessment failed; using the tenant fallback level.")
        return PriorityLevelSelection(fallback_level_id, priority_assessment_failed=True)


def _fallback_level_id(assessment_input: PriorityAssessmentInput) -> UUID:
    for level in assessment_input.tenant_priority_levels:
        if level.is_fallback_when_assessment_fails:
            return level.priority_level_id
    raise ValueError("The snapshot has no fallback priority level; Core Service must always send one.")
