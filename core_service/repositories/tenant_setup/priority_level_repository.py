"""`SqlAlchemyPriorityLevelRepository`: implements `PriorityLevelReader` and `PriorityLevelWriter` (D15).

The only place that converts between `PriorityLevelRow` and `PriorityLevel`.
"""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from core_service.repositories.tenant_setup.priority_level_repository_protocols import FallbackPriorityLevelMissing
from core_service.repositories.tenant_setup.priority_level_tables import PriorityLevelRow
from core_service.tenant_setup.priority_level import PriorityLevel, order_by_urgency, order_for_display


class SqlAlchemyPriorityLevelRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def list_active_priority_levels(self) -> list[PriorityLevel]:
        rows = self._session.scalars(select(PriorityLevelRow).where(PriorityLevelRow.is_active)).all()
        return order_by_urgency(_priority_level_from_row(row) for row in rows)

    def list_all_priority_levels(self) -> list[PriorityLevel]:
        return order_for_display(
            _priority_level_from_row(row) for row in self._session.scalars(select(PriorityLevelRow)).all()
        )

    def find_priority_level(self, priority_level_id: UUID) -> PriorityLevel | None:
        row = self._session.get(PriorityLevelRow, priority_level_id)
        return _priority_level_from_row(row) if row is not None else None

    def get_fallback_priority_level(self) -> PriorityLevel:
        row = self._session.scalars(
            select(PriorityLevelRow).where(
                PriorityLevelRow.is_active, PriorityLevelRow.is_fallback_when_assessment_fails
            )
        ).one_or_none()
        if row is None:
            raise FallbackPriorityLevelMissing("The tenant has no active fallback priority level.")
        return _priority_level_from_row(row)

    def lock_priority_levels_for_editing(self) -> list[PriorityLevel]:
        # SHARE ROW EXCLUSIVE blocks other editors (and itself) but not readers.
        self._session.execute(text("LOCK TABLE priority_levels IN SHARE ROW EXCLUSIVE MODE"))
        return self.list_all_priority_levels()

    def save_priority_level_set(self, priority_levels: Sequence[PriorityLevel]) -> None:
        self._session.execute(
            text(
                "SET CONSTRAINTS priority_levels_single_fallback, "
                "priority_levels_distinct_active_minimum_urgency_score DEFERRED"
            )
        )
        for level in priority_levels:
            self._session.merge(_row_from_priority_level(level))
        self._session.flush()


def _priority_level_from_row(row: PriorityLevelRow) -> PriorityLevel:
    return PriorityLevel(
        priority_level_id=row.priority_level_id,
        name_ar=row.name_ar,
        name_en=row.name_en,
        minimum_urgency_score=row.minimum_urgency_score,
        trigger_keywords=tuple(row.trigger_keywords),
        is_fallback_when_assessment_fails=row.is_fallback_when_assessment_fails,
        is_active=row.is_active,
        due_within_days=row.due_within_days,
    )


def _row_from_priority_level(level: PriorityLevel) -> PriorityLevelRow:
    return PriorityLevelRow(
        priority_level_id=level.priority_level_id,
        name_ar=level.name_ar,
        name_en=level.name_en,
        minimum_urgency_score=level.minimum_urgency_score,
        trigger_keywords=list(level.trigger_keywords),
        is_fallback_when_assessment_fails=level.is_fallback_when_assessment_fails,
        is_active=level.is_active,
        due_within_days=level.due_within_days,
    )
