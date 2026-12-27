"""Request and response bodies of the roles routes (FR-07)."""

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.roles_and_permissions.role import (
    MAXIMUM_ROLE_NAME_LENGTH,
    RoleChanges,
    RoleWithEmployeeCount,
)

RoleName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_ROLE_NAME_LENGTH)]


class RoleResponse(BaseModel):
    role_id: UUID
    name_ar: str
    name_en: str
    permission_codes: list[PermissionCode]
    is_default: bool
    employee_count: int

    @classmethod
    def from_role(cls, item: RoleWithEmployeeCount) -> "RoleResponse":
        role = item.role
        return cls(
            role_id=role.role_id,
            name_ar=role.name_ar,
            name_en=role.name_en,
            permission_codes=sorted(role.permission_codes),
            is_default=role.is_default,
            employee_count=item.employee_count,
        )


class RoleDefinitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name_ar: RoleName
    name_en: RoleName
    permission_codes: list[PermissionCode]


class RoleRevisionRequest(BaseModel):
    """Only the fields sent are changed; a field sent as null is ignored."""

    model_config = ConfigDict(extra="forbid")

    name_ar: RoleName | None = None
    name_en: RoleName | None = None
    permission_codes: list[PermissionCode] | None = None

    def sent_changes(self) -> RoleChanges:
        changes = self.model_dump(exclude_unset=True, exclude_none=True)
        if "permission_codes" in changes:
            changes["permission_codes"] = frozenset(changes["permission_codes"])
        return RoleChanges(**changes)
