"""A complaint type defined by the tenant admin (D17), independent of any database.

A type belongs to one of the tenant's departments and carries one of its priority
levels. The customer may choose a type when submitting; its level then comes
after the tenant keywords and before the urgency score (`ComplaintTypePriorityRule`
in the AI Microservice). A type is never deleted, only deactivated.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TypedDict
from uuid import UUID

MAXIMUM_COMPLAINT_TYPE_NAME_LENGTH = 80


@dataclass(frozen=True, slots=True)
class ComplaintType:
    complaint_type_id: UUID
    department_id: UUID
    name_ar: str
    name_en: str
    priority_level_id: UUID
    is_active: bool


class ComplaintTypeChanges(TypedDict, total=False):
    """The fields a revision may change. Only the keys present are changed."""

    department_id: UUID
    name_ar: str
    name_en: str
    priority_level_id: UUID
    is_active: bool


def order_complaint_types_for_display(complaint_types: Iterable[ComplaintType]) -> list[ComplaintType]:
    """Active types first, each group by English name."""
    return sorted(complaint_types, key=lambda item: (not item.is_active, item.name_en.casefold()))
