"""The only reader and writer of `super_admin_accounts` in the directory database (FR-01), with its small interfaces (ISP)."""

from typing import Protocol
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from core_service.authentication.super_admin_account import SuperAdminAccount, SuperAdminCredentials
from core_service.repositories.directory_db.directory_database_tables import SuperAdminAccountRow


class SuperAdminAccountReader(Protocol):
    def find_super_admin_account(self, super_admin_account_id: UUID) -> SuperAdminAccount | None: ...


class SuperAdminCredentialsReader(Protocol):
    def find_super_admin_credentials_by_email(self, email: str) -> SuperAdminCredentials | None:
        """The email is compared without case."""
        ...


class PlatformSetupState(Protocol):
    def count_super_admin_accounts(self) -> int: ...


class PlatformSetupWriter(Protocol):
    def lock_super_admin_accounts_for_setup(self) -> int:
        """Locks the table against a second setup at the same moment, until the end of the transaction; returns the count."""
        ...

    def add_super_admin_account(self, account: SuperAdminAccount, password_hash: str) -> None: ...


class SqlAlchemySuperAdminAccountRepository:
    def __init__(self, directory_database_session: Session) -> None:
        self._session = directory_database_session

    def find_super_admin_account(self, super_admin_account_id: UUID) -> SuperAdminAccount | None:
        row = self._session.get(SuperAdminAccountRow, super_admin_account_id)
        return _account_from_row(row) if row is not None else None

    def find_super_admin_credentials_by_email(self, email: str) -> SuperAdminCredentials | None:
        row = self._session.scalars(
            select(SuperAdminAccountRow).where(func.lower(SuperAdminAccountRow.email) == email.strip().lower())
        ).one_or_none()
        return SuperAdminCredentials(_account_from_row(row), row.password_hash) if row is not None else None

    def count_super_admin_accounts(self) -> int:
        return self._session.scalar(select(func.count()).select_from(SuperAdminAccountRow))

    def lock_super_admin_accounts_for_setup(self) -> int:
        # SHARE ROW EXCLUSIVE blocks a second setup (and itself) but not readers.
        self._session.execute(text("LOCK TABLE super_admin_accounts IN SHARE ROW EXCLUSIVE MODE"))
        return self.count_super_admin_accounts()

    def add_super_admin_account(self, account: SuperAdminAccount, password_hash: str) -> None:
        self._session.add(
            SuperAdminAccountRow(
                super_admin_account_id=account.super_admin_account_id,
                email=account.email,
                display_name=account.display_name,
                password_hash=password_hash,
                password_version=account.password_version,
            )
        )
        self._session.flush()


def _account_from_row(row: SuperAdminAccountRow) -> SuperAdminAccount:
    return SuperAdminAccount(row.super_admin_account_id, row.email, row.display_name, row.password_version)
