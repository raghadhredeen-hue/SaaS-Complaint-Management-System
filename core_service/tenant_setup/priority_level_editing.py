"""`PriorityLevelEditor`: the tenant admin defines and revises priority levels (ADR-016).

It only coordinates (SRP): the writer locks and stores, the validator checks the
rules of the set. It depends on their interfaces, not on SQLAlchemy or on the
HTTP DTOs (DIP). Every change returns the whole saved set, because one change
can move the fallback flag or the urgency order of other levels.
"""

from collections.abc import Iterable, Sequence
from dataclasses import replace
from decimal import Decimal
from uuid import UUID, uuid4

from core_service.repositories.tenant_setup.priority_level_repository_protocols import PriorityLevelWriter
from core_service.tenant_setup.priority_level import PriorityLevel, PriorityLevelChanges, cleaned_trigger_keywords
from core_service.tenant_setup.priority_level_set_validation import PriorityLevelSetValidator
from core_service.tenant_setup.tenant_setup_domain_errors import PriorityLevelNotFound


class PriorityLevelEditor:
    def __init__(
        self,
        priority_level_writer: PriorityLevelWriter,
        priority_level_set_validator: PriorityLevelSetValidator,
    ) -> None:
        self._priority_level_writer = priority_level_writer
        self._priority_level_set_validator = priority_level_set_validator

    def define_priority_level(
        self,
        *,
        name_ar: str,
        name_en: str,
        minimum_urgency_score: Decimal,
        trigger_keywords: Iterable[str] = (),
        is_fallback_when_assessment_fails: bool = False,
        due_within_days: int | None = None,
    ) -> list[PriorityLevel]:
        current_levels = self._priority_level_writer.lock_priority_levels_for_editing()
        new_level = PriorityLevel(
            priority_level_id=uuid4(),
            name_ar=name_ar,
            name_en=name_en,
            minimum_urgency_score=minimum_urgency_score,
            trigger_keywords=cleaned_trigger_keywords(trigger_keywords),
            is_fallback_when_assessment_fails=is_fallback_when_assessment_fails,
            is_active=True,
            due_within_days=due_within_days,
        )
        proposed_levels = [*current_levels, new_level]
        if new_level.is_fallback_when_assessment_fails:
            proposed_levels = _with_single_fallback(proposed_levels, new_level.priority_level_id)
        return self._validate_and_save(proposed_levels)

    def revise_priority_level(self, priority_level_id: UUID, changes: PriorityLevelChanges) -> list[PriorityLevel]:
        current_levels = self._priority_level_writer.lock_priority_levels_for_editing()
        target_level = next(
            (level for level in current_levels if level.priority_level_id == priority_level_id), None
        )
        if target_level is None:
            raise PriorityLevelNotFound(priority_level_id)

        changes = dict(changes)
        if "trigger_keywords" in changes:
            changes["trigger_keywords"] = cleaned_trigger_keywords(changes["trigger_keywords"])
        revised_level = replace(target_level, **changes)
        proposed_levels = [
            revised_level if level.priority_level_id == priority_level_id else level for level in current_levels
        ]
        if changes.get("is_fallback_when_assessment_fails") is True:
            proposed_levels = _with_single_fallback(proposed_levels, priority_level_id)
        return self._validate_and_save(proposed_levels)

    def _validate_and_save(self, proposed_levels: list[PriorityLevel]) -> list[PriorityLevel]:
        self._priority_level_set_validator.ensure_valid(proposed_levels)
        self._priority_level_writer.save_priority_level_set(proposed_levels)
        return proposed_levels


def _with_single_fallback(priority_levels: Sequence[PriorityLevel], fallback_level_id: UUID) -> list[PriorityLevel]:
    return [
        replace(level, is_fallback_when_assessment_fails=level.priority_level_id == fallback_level_id)
        for level in priority_levels
    ]
