"""`SqlAlchemyRoleRepository`: implements the interfaces in `role_repository_protocols.py`.

The only place that converts between `RoleRow` / `RolePermissionRow` and `Role`.
"""

from collections import defaultdict
from uuid import UUID

from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core_service.authentication.authentication_domain_errors import RoleHasEmployees
from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.roles_and_permissions.role import Role, RoleWithEmployeeCount
from core_service.repositories.authentication.role_tables import RolePermissionRow, RoleRow
from core_service.repositories.authentication.user_account_tables import UserAccountRow


class SqlAlchemyRoleRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def list_roles_with_employee_counts(self) -> list[RoleWithEmployeeCount]:
        counts = dict(
            self._session.execute(
                select(UserAccountRow.role_id, func.count())
                .where(UserAccountRow.role_id.is_not(None))
                .group_by(UserAccountRow.role_id)
            ).all()
        )
        return [RoleWithEmployeeCount(role, counts.get(role.role_id, 0)) for role in self._all_roles()]

    def find_role(self, role_id: UUID) -> Role | None:
        row = self._session.get(RoleRow, role_id)
        return self._roles_from_rows([row])[0] if row is not None else None

    def find_role_for_assignment(self, role_id: UUID) -> Role | None:
        # FOR KEY SHARE: a concurrent deletion waits for this transaction, and the employee keeps a role that exists.
        row = self._session.scalars(select(RoleRow).where(RoleRow.role_id == role_id).with_for_update(key_share=True)).one_or_none()
        return self._roles_from_rows([row])[0] if row is not None else None

    def find_default_role(self) -> Role:
        row = self._session.scalars(select(RoleRow).where(RoleRow.is_default)).one()
        return self._roles_from_rows([row])[0]

    def permission_codes_of_role(self, role_id: UUID) -> frozenset[PermissionCode]:
        codes = self._session.scalars(
            select(RolePermissionRow.permission_code).where(RolePermissionRow.role_id == role_id)
        ).all()
        return frozenset(PermissionCode(code) for code in codes)

    def lock_roles_for_editing(self) -> list[Role]:
        # SHARE ROW EXCLUSIVE blocks other editors (and itself) but not readers.
        self._session.execute(text("LOCK TABLE roles IN SHARE ROW EXCLUSIVE MODE"))
        return self._all_roles()

    def save_role(self, role: Role) -> None:
        self._session.merge(
            RoleRow(role_id=role.role_id, name_ar=role.name_ar, name_en=role.name_en, is_default=role.is_default)
        )
        self._session.flush()
        self._session.execute(delete(RolePermissionRow).where(RolePermissionRow.role_id == role.role_id))
        self._session.add_all(
            RolePermissionRow(role_id=role.role_id, permission_code=code.value) for code in sorted(role.permission_codes)
        )
        self._session.flush()

    def count_employees_with_role(self, role_id: UUID) -> int:
        return self._session.scalar(
            select(func.count()).select_from(UserAccountRow).where(UserAccountRow.role_id == role_id)
        )

    def delete_role(self, role_id: UUID) -> None:
        try:
            with self._session.begin_nested():  # a savepoint: a refused deletion leaves the transaction usable
                self._session.execute(delete(RoleRow).where(RoleRow.role_id == role_id))
        except IntegrityError as error:
            if "user_accounts_role_id_fkey" in str(error.orig):
                raise RoleHasEmployees(self.count_employees_with_role(role_id)) from error
            raise

    def _all_roles(self) -> list[Role]:
        roles = self._roles_from_rows(self._session.scalars(select(RoleRow)).all())
        return sorted(roles, key=lambda role: (not role.is_default, role.name_en.casefold()))

    def _roles_from_rows(self, rows: list[RoleRow]) -> list[Role]:
        codes_by_role: dict[UUID, set[PermissionCode]] = defaultdict(set)
        role_ids = [row.role_id for row in rows]
        if role_ids:
            for role_id, code in self._session.execute(
                select(RolePermissionRow.role_id, RolePermissionRow.permission_code).where(
                    RolePermissionRow.role_id.in_(role_ids)
                )
            ):
                codes_by_role[role_id].add(PermissionCode(code))
        return [
            Role(row.role_id, row.name_ar, row.name_en, frozenset(codes_by_role[row.role_id]), row.is_default)
            for row in rows
        ]
