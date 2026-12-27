"""A role defined by the tenant admin (FR-07), independent of any database.

A role is a named choice among the employee's own permissions (`EMPLOYEE_PERMISSION_CODES`):
it narrows what an employee may do on the complaints assigned to them, and never adds anything.
Every employee has exactly one role. Each tenant has one default role, «موظف» / "Employee",
created with both permissions by migration 0015: new employees start with it, and it cannot
be deleted. A role with employees cannot be deleted either, until they are moved to another one.
"""

from dataclasses import dataclass
from typing import TypedDict
from uuid import UUID

from core_service.authentication.permission_catalog import PermissionCode

MAXIMUM_ROLE_NAME_LENGTH = 80


@dataclass(frozen=True, slots=True)
class Role:
    role_id: UUID
    name_ar: str
    name_en: str
    permission_codes: frozenset[PermissionCode]
    is_default: bool = False


@dataclass(frozen=True, slots=True)
class RoleWithEmployeeCount:
    role: Role
    employee_count: int


class RoleChanges(TypedDict, total=False):
    """The fields a revision may change. Only the keys present are changed."""

    name_ar: str
    name_en: str
    permission_codes: frozenset[PermissionCode]
