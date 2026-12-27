"""A department defined by the tenant admin (FR-05, with FR-31 merged in: D3), independent of any database.

Departments are the complaint categories: the AI Microservice suggests one of
the tenant's active departments, and a person can route a complaint to one
manually (FR-14). The description helps the classifier tell departments apart.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TypedDict
from uuid import UUID

MAXIMUM_DEPARTMENT_NAME_LENGTH = 80
MAXIMUM_DEPARTMENT_DESCRIPTION_LENGTH = 1000


@dataclass(frozen=True, slots=True)
class Department:
    department_id: UUID
    name_ar: str
    name_en: str
    description: str
    is_active: bool


class DepartmentChanges(TypedDict, total=False):
    """The fields a revision may change. Only the keys present are changed."""

    name_ar: str
    name_en: str
    description: str
    is_active: bool


def order_departments_for_display(departments: Iterable[Department]) -> list[Department]:
    """Active departments first, each group by English name."""
    return sorted(departments, key=lambda department: (not department.is_active, department.name_en.casefold()))
