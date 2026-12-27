"""`SqlAlchemyPermissionDelegationRepository`: implements the interfaces in `permission_delegation_repository_protocols.py`."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.permission_delegations.permission_delegation import PermissionDelegation
from core_service.repositories.authentication.permission_delegation_tables import PermissionDelegationRow


class SqlAlchemyPermissionDelegationRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def delegated_permission_codes_of(self, account_id: UUID) -> frozenset[PermissionCode]:
        codes = self._session.scalars(
            select(PermissionDelegationRow.permission_code).where(PermissionDelegationRow.delegate_account_id == account_id)
        )
        known = {code.value for code in PermissionCode}
        return frozenset(PermissionCode(code) for code in codes if code in known)

    def list_permission_delegations(self) -> list[PermissionDelegation]:
        rows = self._session.scalars(select(PermissionDelegationRow).order_by(PermissionDelegationRow.granted_at))
        return [_delegation_from_row(row) for row in rows]

    def find_permission_delegation(self, permission_delegation_id: UUID) -> PermissionDelegation | None:
        row = self._session.get(PermissionDelegationRow, permission_delegation_id)
        return _delegation_from_row(row) if row else None

    def add_permission_delegation(self, permission_delegation: PermissionDelegation) -> None:
        self._session.add(
            PermissionDelegationRow(
                permission_delegation_id=permission_delegation.permission_delegation_id,
                delegate_account_id=permission_delegation.delegate_account_id,
                permission_code=permission_delegation.permission_code.value,
                granted_by_account_id=permission_delegation.granted_by_account_id,
                granted_at=permission_delegation.granted_at,
            )
        )
        self._session.flush()

    def remove_permission_delegations_of(self, account_id: UUID) -> list[PermissionCode]:
        codes = self._session.scalars(
            delete(PermissionDelegationRow)
            .where(PermissionDelegationRow.delegate_account_id == account_id)
            .returning(PermissionDelegationRow.permission_code)
        ).all()
        return sorted(PermissionCode(code) for code in codes)

    def remove_permission_delegation(self, permission_delegation_id: UUID) -> None:
        self._session.execute(
            delete(PermissionDelegationRow).where(
                PermissionDelegationRow.permission_delegation_id == permission_delegation_id
            )
        )


def _delegation_from_row(row: PermissionDelegationRow) -> PermissionDelegation:
    return PermissionDelegation(
        permission_delegation_id=row.permission_delegation_id,
        delegate_account_id=row.delegate_account_id,
        permission_code=PermissionCode(row.permission_code),
        granted_by_account_id=row.granted_by_account_id,
        granted_at=row.granted_at,
    )
