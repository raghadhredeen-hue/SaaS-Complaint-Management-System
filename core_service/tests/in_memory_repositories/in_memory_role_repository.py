"""In-memory roles, for the role and employee use-case tests. Employees are counted from a user account repository."""

from uuid import UUID, uuid4

from core_service.authentication.permission_catalog import EMPLOYEE_PERMISSION_CODES, PermissionCode
from core_service.authentication.roles_and_permissions.role import Role, RoleWithEmployeeCount

DEFAULT_ROLE_ID = UUID("00000000-0000-0000-0000-0000000000d1")


def default_role() -> Role:
    return Role(DEFAULT_ROLE_ID, "موظف", "Employee", EMPLOYEE_PERMISSION_CODES, is_default=True)


class InMemoryRoleRepository:
    def __init__(self, roles: list[Role] | None = None, user_account_repository=None) -> None:
        self.roles = {role.role_id: role for role in (roles if roles is not None else [default_role()])}
        self._user_accounts = user_account_repository
        self.deleted_role_ids: list[UUID] = []

    def list_roles_with_employee_counts(self) -> list[RoleWithEmployeeCount]:
        ordered = sorted(self.roles.values(), key=lambda role: (not role.is_default, role.name_en.casefold()))
        return [RoleWithEmployeeCount(role, self.count_employees_with_role(role.role_id)) for role in ordered]

    def find_role(self, role_id: UUID) -> Role | None:
        return self.roles.get(role_id)

    def find_role_for_assignment(self, role_id: UUID) -> Role | None:
        return self.roles.get(role_id)

    def find_default_role(self) -> Role:
        return next(role for role in self.roles.values() if role.is_default)

    def permission_codes_of_role(self, role_id: UUID) -> frozenset[PermissionCode]:
        role = self.roles.get(role_id)
        return role.permission_codes if role is not None else frozenset()

    def lock_roles_for_editing(self) -> list[Role]:
        return list(self.roles.values())

    def save_role(self, role: Role) -> None:
        self.roles[role.role_id] = role

    def count_employees_with_role(self, role_id: UUID) -> int:
        if self._user_accounts is None:
            return 0
        return sum(1 for account in self._user_accounts.accounts.values() if account.role_id == role_id)

    def delete_role(self, role_id: UUID) -> None:
        del self.roles[role_id]
        self.deleted_role_ids.append(role_id)


def new_role(name_ar: str, name_en: str, *codes: PermissionCode) -> Role:
    return Role(uuid4(), name_ar, name_en, frozenset(codes))
