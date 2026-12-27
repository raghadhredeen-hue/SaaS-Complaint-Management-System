"""`SqlAlchemyUserAccountRepository`: implements the interfaces in `user_account_repository_protocols.py`."""

from collections.abc import Iterable
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import EmailAlreadyRegistered
from core_service.authentication.user_accounts.user_account import (
    InterfaceLanguage,
    UserAccount,
    UserAccountCredentials,
)
from core_service.repositories.authentication.user_account_tables import UserAccountRow


class SqlAlchemyUserAccountRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def find_credentials_by_email(self, email: str) -> UserAccountCredentials | None:
        row = self._session.scalars(
            select(UserAccountRow).where(func.lower(UserAccountRow.email) == email.strip().lower())
        ).one_or_none()
        return UserAccountCredentials(_user_account_from_row(row), row.password_hash) if row else None

    def find_credentials_by_account_id(self, user_account_id: UUID) -> UserAccountCredentials | None:
        row = self._session.get(UserAccountRow, user_account_id)
        return UserAccountCredentials(_user_account_from_row(row), row.password_hash) if row else None

    def find_active_user_account(self, user_account_id: UUID) -> UserAccount | None:
        row = self._session.get(UserAccountRow, user_account_id)
        return _user_account_from_row(row) if row is not None and row.is_active else None

    def list_active_employee_accounts(self) -> list[UserAccount]:
        return self._active_accounts_of_type(AccountType.TENANT_EMPLOYEE)

    def list_employee_accounts(self, include_inactive: bool) -> list[UserAccount]:
        if not include_inactive:
            return self.list_active_employee_accounts()
        rows = self._session.scalars(
            select(UserAccountRow)
            .where(UserAccountRow.account_type == AccountType.TENANT_EMPLOYEE)
            .order_by(UserAccountRow.display_name)
        )
        return [_user_account_from_row(row) for row in rows]

    def list_active_tenant_admin_accounts(self) -> list[UserAccount]:
        return self._active_accounts_of_type(AccountType.TENANT_ADMIN)

    def _active_accounts_of_type(self, account_type: AccountType) -> list[UserAccount]:
        rows = self._session.scalars(
            select(UserAccountRow)
            .where(UserAccountRow.account_type == account_type, UserAccountRow.is_active.is_(True))
            .order_by(UserAccountRow.display_name)
        )
        return [_user_account_from_row(row) for row in rows]

    def display_names_of(self, user_account_ids: Iterable[UUID]) -> dict[UUID, str]:
        wanted = set(user_account_ids)
        if not wanted:
            return {}
        rows = self._session.execute(
            select(UserAccountRow.user_account_id, UserAccountRow.display_name).where(
                UserAccountRow.user_account_id.in_(wanted)
            )
        ).all()
        return {account_id: display_name for account_id, display_name in rows}

    def replace_password(self, user_account_id: UUID, expected_password_version: int, new_password_hash: str) -> bool:
        result = self._session.execute(
            update(UserAccountRow)
            .where(
                UserAccountRow.user_account_id == user_account_id,
                UserAccountRow.password_version == expected_password_version,
            )
            .values(password_hash=new_password_hash, password_version=UserAccountRow.password_version + 1)
        )
        return result.rowcount == 1

    def add_user_account(self, user_account: UserAccount, password_hash: str) -> None:
        row = UserAccountRow(
            user_account_id=user_account.user_account_id,
            email=user_account.email.strip(),
            password_hash=password_hash,
            display_name=user_account.display_name,
            account_type=user_account.account_type,
            preferred_language=user_account.preferred_language,
            is_active=user_account.is_active,
            department_id=user_account.department_id,
            phone_number=user_account.phone_number,
            role_id=user_account.role_id,
        )
        try:
            with self._session.begin_nested():  # a savepoint: a refused insert is undone alone, and leaves nothing pending
                self._session.add(row)
        except IntegrityError as error:
            if "user_accounts_email_unique" in str(error.orig):
                raise EmailAlreadyRegistered() from error
            raise

    def lock_employee_account(self, employee_account_id: UUID) -> UserAccount | None:
        row = self._session.get(UserAccountRow, employee_account_id, with_for_update=True)
        return _user_account_from_row(row) if row is not None and row.account_type == AccountType.TENANT_EMPLOYEE else None

    def save_employee_account_activity(self, employee_account_id: UUID, is_active: bool) -> None:
        row = self._session.get(UserAccountRow, employee_account_id)
        row.is_active = is_active
        self._session.flush()

    def save_employee_account(self, employee_account: UserAccount) -> None:
        row = self._session.get(UserAccountRow, employee_account.user_account_id)
        row.display_name = employee_account.display_name
        row.department_id = employee_account.department_id
        row.preferred_language = employee_account.preferred_language
        row.role_id = employee_account.role_id
        self._session.flush()

    def save_profile(
        self, user_account_id: UUID, display_name: str, phone_number: str | None, preferred_language: InterfaceLanguage
    ) -> UserAccount:
        row = self._session.get(UserAccountRow, user_account_id, with_for_update=True)
        row.display_name = display_name
        row.phone_number = phone_number
        row.preferred_language = preferred_language
        self._session.flush()
        return _user_account_from_row(row)


def _user_account_from_row(row: UserAccountRow) -> UserAccount:
    return UserAccount(
        user_account_id=row.user_account_id,
        email=row.email,
        display_name=row.display_name,
        account_type=row.account_type,
        preferred_language=row.preferred_language,
        is_active=row.is_active,
        department_id=row.department_id,
        password_version=row.password_version,
        phone_number=row.phone_number,
        role_id=row.role_id,
    )
