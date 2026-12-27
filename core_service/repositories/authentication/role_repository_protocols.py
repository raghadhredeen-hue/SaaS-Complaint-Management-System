"""Small interfaces on `roles` and `role_permissions`, one per reader or writer (ISP)."""

from typing import Protocol
from uuid import UUID

from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.roles_and_permissions.role import Role, RoleWithEmployeeCount


class RoleReader(Protocol):
    def list_roles_with_employee_counts(self) -> list[RoleWithEmployeeCount]:
        """The default role first, then by English name (as departments)."""
        ...

    def find_role(self, role_id: UUID) -> Role | None: ...

    def find_default_role(self) -> Role: ...


class AssignableRoleReader(Protocol):
    """Used when an employee is given a role (FR-06, FR-07)."""

    def find_role_for_assignment(self, role_id: UUID) -> Role | None:
        """The role, kept from being deleted until the end of the transaction. None when there is no such role."""
        ...


class RolePermissionCodeReader(Protocol):
    """Read on every authenticated request of an employee, to narrow their permissions to their role's."""

    def permission_codes_of_role(self, role_id: UUID) -> frozenset[PermissionCode]: ...


class RoleWriter(Protocol):
    def lock_roles_for_editing(self) -> list[Role]:
        """Every role, locked against other editors until the end of the transaction (names stay unique)."""
        ...

    def save_role(self, role: Role) -> None: ...

    def count_employees_with_role(self, role_id: UUID) -> int: ...

    def delete_role(self, role_id: UUID) -> None:
        """Raises `RoleHasEmployees` when an employee was given the role in the meantime (the foreign key decides)."""
        ...
