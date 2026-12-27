"""In-memory implementation of `PriorityLevelReader` and `PriorityLevelWriter`.

Passes the same contract test as `SqlAlchemyPriorityLevelRepository` (LSP), so
use-case tests can run without a database.
"""

from collections.abc import Iterable, Sequence
from uuid import UUID

from core_service.repositories.tenant_setup.priority_level_repository_protocols import FallbackPriorityLevelMissing
from core_service.tenant_setup.priority_level import PriorityLevel, order_by_urgency, order_for_display


class InMemoryPriorityLevelRepository:
    def __init__(self, priority_levels: Iterable[PriorityLevel] = ()) -> None:
        self._levels_by_id: dict[UUID, PriorityLevel] = {level.priority_level_id: level for level in priority_levels}
        self.editing_lock_count = 0
        self.save_count = 0

    def list_active_priority_levels(self) -> list[PriorityLevel]:
        return order_by_urgency(self._levels_by_id.values())

    def list_all_priority_levels(self) -> list[PriorityLevel]:
        return order_for_display(self._levels_by_id.values())

    def find_priority_level(self, priority_level_id: UUID) -> PriorityLevel | None:
        return self._levels_by_id.get(priority_level_id)

    def get_fallback_priority_level(self) -> PriorityLevel:
        for level in self._levels_by_id.values():
            if level.is_active and level.is_fallback_when_assessment_fails:
                return level
        raise FallbackPriorityLevelMissing("The tenant has no active fallback priority level.")

    def lock_priority_levels_for_editing(self) -> list[PriorityLevel]:
        self.editing_lock_count += 1
        return self.list_all_priority_levels()

    def save_priority_level_set(self, priority_levels: Sequence[PriorityLevel]) -> None:
        self.save_count += 1
        for level in priority_levels:
            self._levels_by_id[level.priority_level_id] = level
