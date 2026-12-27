"""`RoleManagement`: the tenant admin defines, revises and deletes roles (FR-07).

- A role's permissions are chosen among the employee's own (`EMPLOYEE_PERMISSION_CODES`); any other
  code is refused (`RolePermissionCodeNotAssignable`). A role may hold none: its employees then only
  see the complaints assigned to them.
- Names are unique in each language, compared without case and extra spaces (`RoleNameTaken`).
- The default role cannot be deleted (`DefaultRoleCannotBeDeleted`), nor a role that employees have
  (`RoleHasEmployees`, with their number): they are moved to another role first, on the employees page.
"""

from collections.abc import Callable, Iterable
from dataclasses import replace
from uuid import UUID, uuid4

from core_service.authentication.authentication_domain_errors import (
    DefaultRoleCannotBeDeleted,
    RoleHasEmployees,
    RoleNameTaken,
    RoleNotFound,
    RolePermissionCodeNotAssignable,
)
from core_service.authentication.permission_catalog import EMPLOYEE_PERMISSION_CODES, PermissionCode
from core_service.authentication.roles_and_permissions.role import Role, RoleChanges
from core_service.repositories.authentication.role_repository_protocols import RoleWriter


class RoleManagement:
    def __init__(self, role_writer: RoleWriter, new_role_id: Callable[[], UUID] = uuid4) -> None:
        self._role_writer = role_writer
        self._new_role_id = new_role_id

    def define_role(self, *, name_ar: str, name_en: str, permission_codes: Iterable[PermissionCode]) -> Role:
        current_roles = self._role_writer.lock_roles_for_editing()
        role = Role(self._new_role_id(), _cleaned(name_ar), _cleaned(name_en), _assignable(permission_codes))
        _ensure_names_are_free(role, current_roles)
        self._role_writer.save_role(role)
        return role

    def revise_role(self, role_id: UUID, changes: RoleChanges) -> Role:
        current_roles = self._role_writer.lock_roles_for_editing()
        current = next((role for role in current_roles if role.role_id == role_id), None)
        if current is None:
            raise RoleNotFound(role_id)
        revised = replace(
            current,
            name_ar=_cleaned(changes.get("name_ar", current.name_ar)),
            name_en=_cleaned(changes.get("name_en", current.name_en)),
            permission_codes=_assignable(changes.get("permission_codes", current.permission_codes)),
        )
        _ensure_names_are_free(revised, current_roles)
        self._role_writer.save_role(revised)
        return revised

    def delete_role(self, role_id: UUID) -> None:
        current_roles = self._role_writer.lock_roles_for_editing()
        role = next((item for item in current_roles if item.role_id == role_id), None)
        if role is None:
            raise RoleNotFound(role_id)
        if role.is_default:
            raise DefaultRoleCannotBeDeleted()
        employee_count = self._role_writer.count_employees_with_role(role_id)
        if employee_count:
            raise RoleHasEmployees(employee_count)
        self._role_writer.delete_role(role_id)


def _cleaned(name: str) -> str:
    return " ".join(name.split())


def _assignable(permission_codes: Iterable[PermissionCode]) -> frozenset[PermissionCode]:
    codes = frozenset(permission_codes)
    refused = codes - EMPLOYEE_PERMISSION_CODES
    if refused:
        raise RolePermissionCodeNotAssignable(sorted(refused)[0])
    return codes


def _ensure_names_are_free(candidate: Role, current_roles: list[Role]) -> None:
    others = [role for role in current_roles if role.role_id != candidate.role_id]
    for language, candidate_name in (("ar", candidate.name_ar), ("en", candidate.name_en)):
        taken = {(role.name_ar if language == "ar" else role.name_en).casefold() for role in others}
        if candidate_name.casefold() in taken:
            raise RoleNameTaken(language)
