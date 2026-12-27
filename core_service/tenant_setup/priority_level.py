"""A priority level defined by the tenant admin (ADR-016), independent of any database.

`PriorityLevel` is what use cases, protocols and tests exchange. The SQLAlchemy
mapping is `PriorityLevelRow` in `priority_level_tables.py`; only the repository
converts between the two, so the business code never depends on SQLAlchemy.

The urgency rank is not stored. It is the position of an active level when the
levels are ordered by `minimum_urgency_score`, highest first: a more urgent
level needs a higher score. Storing the rank as well would define the same
order twice.

This file is also the only definition of:
- the display order (active by urgency, then inactive by English name);
- the default set every new tenant starts with (seeded at provisioning);
- how trigger keywords are cleaned before they are stored;
- the maximum name length, used by the DTOs and the table.

Sprint 2 (platform administration and tenant setup): the default set is seeded and read, for the complaint
types' levels (FR-31); editing the levels (`priority_level_editing.py`) returns with Sprint 4.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from typing import TypedDict
from uuid import UUID, uuid4

MAXIMUM_PRIORITY_LEVEL_NAME_LENGTH = 60


MAXIMUM_DUE_WITHIN_DAYS = 365  # FR-34: the default due date is at most a year after submission


@dataclass(frozen=True, slots=True)
class PriorityLevel:
    priority_level_id: UUID
    name_ar: str
    name_en: str
    minimum_urgency_score: Decimal
    trigger_keywords: tuple[str, ...]
    is_fallback_when_assessment_fails: bool
    is_active: bool
    due_within_days: int | None = None  # FR-34: a complaint at this level is due this many days after submission


class PriorityLevelChanges(TypedDict, total=False):
    """The fields a revision may change. Only the keys present are changed."""

    name_ar: str
    name_en: str
    minimum_urgency_score: Decimal
    trigger_keywords: tuple[str, ...]
    is_fallback_when_assessment_fails: bool
    is_active: bool
    due_within_days: int | None


def cleaned_trigger_keywords(trigger_keywords: Iterable[str]) -> tuple[str, ...]:
    """Collapses inner spaces, drops empty entries and duplicates, keeps the admin's order."""
    cleaned: list[str] = []
    for keyword in trigger_keywords:
        collapsed = " ".join(keyword.split())
        if collapsed and collapsed not in cleaned:
            cleaned.append(collapsed)
    return tuple(cleaned)


def order_by_urgency(priority_levels: Iterable[PriorityLevel]) -> list[PriorityLevel]:
    """The active levels, most urgent first. A level's urgency rank is its index + 1."""
    active_levels = (level for level in priority_levels if level.is_active)
    return sorted(active_levels, key=lambda level: level.minimum_urgency_score, reverse=True)


def ranked_by_urgency(priority_levels: Iterable[PriorityLevel]) -> list[tuple[int, PriorityLevel]]:
    """`(urgency_rank, level)` for each active level, rank 1 being the most urgent: the only rank computation."""
    return list(enumerate(order_by_urgency(priority_levels), start=1))


def order_for_display(priority_levels: Iterable[PriorityLevel]) -> list[PriorityLevel]:
    """Active levels most urgent first, then inactive levels by English name."""
    priority_levels = list(priority_levels)
    inactive = sorted((level for level in priority_levels if not level.is_active), key=lambda level: level.name_en)
    return [*order_by_urgency(priority_levels), *inactive]


def default_priority_levels() -> list[PriorityLevel]:
    """High / Medium / Low, Medium being the fallback. New ids on every call."""
    return [
        PriorityLevel(uuid4(), "عالية", "High", Decimal("0.70"), (), False, True),
        PriorityLevel(uuid4(), "متوسطة", "Medium", Decimal("0.40"), (), True, True),
        PriorityLevel(uuid4(), "منخفضة", "Low", Decimal("0.00"), (), False, True),
    ]
