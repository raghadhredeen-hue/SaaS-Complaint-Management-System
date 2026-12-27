"""The rules a tenant's set of priority levels must keep (ADR-016).

Each rule is one class (SRP). A new rule is a new class added to
`STANDARD_PRIORITY_LEVEL_SET_INVARIANTS`; the validator itself never changes (OCP).
Every invariant either raises `PriorityLevelSetInvalid` or returns nothing (LSP).
"""

from collections.abc import Sequence
from decimal import Decimal
from typing import Protocol

from core_service.tenant_setup.priority_level import PriorityLevel, order_by_urgency
from core_service.tenant_setup.tenant_setup_domain_errors import PriorityLevelSetInvalid


class PriorityLevelSetInvariant(Protocol):
    reason_code: str

    def check(self, priority_levels: Sequence[PriorityLevel]) -> None: ...


class ActiveLevelCountInvariant:
    reason_code = "active_level_count"
    minimum_active_levels = 2
    maximum_active_levels = 5

    def check(self, priority_levels: Sequence[PriorityLevel]) -> None:
        active_count = sum(1 for level in priority_levels if level.is_active)
        if not self.minimum_active_levels <= active_count <= self.maximum_active_levels:
            raise PriorityLevelSetInvalid(
                self.reason_code,
                f"A tenant needs between {self.minimum_active_levels} and "
                f"{self.maximum_active_levels} active priority levels, not {active_count}.",
            )


class SingleActiveFallbackInvariant:
    reason_code = "fallback_level_count"

    def check(self, priority_levels: Sequence[PriorityLevel]) -> None:
        fallback_levels = [level for level in priority_levels if level.is_fallback_when_assessment_fails]
        if len(fallback_levels) != 1 or not fallback_levels[0].is_active:
            raise PriorityLevelSetInvalid(
                self.reason_code,
                "Exactly one active priority level must be the fallback when assessment fails.",
            )


class FullUrgencyScoreCoverageInvariant:
    """Every urgency score from 0 to 1 falls into exactly one active level.

    Holds when the active thresholds are all different (so the urgency order is
    unambiguous) and the least urgent level starts at 0.
    """

    reason_code = "urgency_score_coverage"

    def check(self, priority_levels: Sequence[PriorityLevel]) -> None:
        thresholds = [level.minimum_urgency_score for level in order_by_urgency(priority_levels)]
        if len(set(thresholds)) != len(thresholds):
            raise PriorityLevelSetInvalid(
                self.reason_code, "Two active priority levels cannot have the same minimum urgency score."
            )
        if thresholds and thresholds[-1] != Decimal("0"):
            raise PriorityLevelSetInvalid(
                self.reason_code, "The least urgent active priority level must start at urgency score 0."
            )


STANDARD_PRIORITY_LEVEL_SET_INVARIANTS: tuple[PriorityLevelSetInvariant, ...] = (
    ActiveLevelCountInvariant(),
    SingleActiveFallbackInvariant(),
    FullUrgencyScoreCoverageInvariant(),
)


class PriorityLevelSetValidator:
    def __init__(
        self, invariants: Sequence[PriorityLevelSetInvariant] = STANDARD_PRIORITY_LEVEL_SET_INVARIANTS
    ) -> None:
        self._invariants = tuple(invariants)

    def ensure_valid(self, priority_levels: Sequence[PriorityLevel]) -> None:
        for invariant in self._invariants:
            invariant.check(priority_levels)
