"""Small interfaces on `user_accounts`, one per reader or writer (ISP, D15)."""

from collections.abc import Iterable
from typing import Protocol
from uuid import UUID

from core_service.authentication.user_accounts.user_account import (
    InterfaceLanguage,
    UserAccount,
    UserAccountCredentials,
)


class UserAccountCredentialsReader(Protocol):
    def find_credentials_by_email(self, email: str) -> UserAccountCredentials | None:
        """The email is compared without case."""
        ...

    def find_credentials_by_account_id(self, user_account_id: UUID) -> UserAccountCredentials | None: ...


class ActiveUserAccountReader(Protocol):
    def find_active_user_account(self, user_account_id: UUID) -> UserAccount | None:
        """None when the account does not exist or is inactive."""
        ...


class EmployeeAccountReader(Protocol):
    def list_employee_accounts(self, include_inactive: bool) -> list[UserAccount]:
        """By display name; without `include_inactive`, the active ones only (the pickers' list)."""
        ...

    def list_active_employee_accounts(self) -> list[UserAccount]:
        """Active tenant employees, by display name."""
        ...


class EmployeeAccountWriter(Protocol):
    """Used only by `EmployeeAccountManagement` (FR-06): the fields the tenant admin changes on an employee."""

    def lock_employee_account(self, employee_account_id: UUID) -> UserAccount | None:
        """The employee account, locked until the end of the transaction. None for no account or another account type."""
        ...

    def save_employee_account_activity(self, employee_account_id: UUID, is_active: bool) -> None:
        """Deactivates or reactivates the account (FR-06); nothing else changes, the password neither."""
        ...

    def save_employee_account(self, employee_account: UserAccount) -> None:
        """Stores the display name, the department, the role and the preferred language. The email never changes."""
        ...


class TenantAdminAccountReader(Protocol):
    def list_active_tenant_admin_accounts(self) -> list[UserAccount]:
        """Who is told about a new complaint (FR-22). Ordered by display name."""
        ...


class AccountDisplayNameReader(Protocol):
    def display_names_of(self, user_account_ids: Iterable[UUID]) -> dict[UUID, str]: ...


class UserAccountPasswordWriter(Protocol):
    def replace_password(self, user_account_id: UUID, expected_password_version: int, new_password_hash: str) -> bool:
        """Stores the new hash and raises the password version by one, only if the version is still the expected one.

        False when it is not (the link was already used, or another reset came first): nothing changes then.
        """
        ...


class UserAccountWriter(Protocol):
    def add_user_account(self, user_account: UserAccount, password_hash: str) -> None:
        """Raises `EmailAlreadyRegistered` when another account of the tenant has this email (two registrations at once)."""
        ...


class UserAccountProfileWriter(Protocol):
    """Used only by `OwnProfileEditor` (FR-26): the fields an account changes itself."""

    def save_profile(
        self, user_account_id: UUID, display_name: str, phone_number: str | None, preferred_language: InterfaceLanguage
    ) -> UserAccount: ...
