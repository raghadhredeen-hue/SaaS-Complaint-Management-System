"""In-memory user accounts and permission delegations, for assignment, delegation, registration, employee, profile and password use-case tests."""

from dataclasses import replace
from uuid import UUID

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import EmailAlreadyRegistered
from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.permission_delegations.permission_delegation import PermissionDelegation
from core_service.authentication.user_accounts.user_account import (
    InterfaceLanguage,
    UserAccount,
    UserAccountCredentials,
)


def user_account(account_id: UUID, account_type: AccountType, display_name: str = "حساب", is_active: bool = True,
                 department_id: UUID | None = None) -> UserAccount:
    return UserAccount(account_id, f"{account_id}@tenant.test", display_name, account_type, InterfaceLanguage.ARABIC,
                       is_active, department_id)


class InMemoryUserAccountRepository:
    def __init__(self, accounts: list[UserAccount] | None = None, password_hashes: dict[UUID, str] | None = None) -> None:
        self.accounts = {account.user_account_id: account for account in accounts or []}
        self.password_hashes = dict(password_hashes or {})

    def find_credentials_by_email(self, email: str) -> UserAccountCredentials | None:
        wanted = email.strip().lower()
        for account in self.accounts.values():
            if account.email.lower() == wanted:
                return UserAccountCredentials(account, self.password_hashes.get(account.user_account_id, ""))
        return None

    def find_credentials_by_account_id(self, user_account_id: UUID) -> UserAccountCredentials | None:
        account = self.accounts.get(user_account_id)
        return UserAccountCredentials(account, self.password_hashes.get(user_account_id, "")) if account else None

    def add_user_account(self, user_account: UserAccount, password_hash: str) -> None:
        if self.find_credentials_by_email(user_account.email) is not None:
            raise EmailAlreadyRegistered()
        self.accounts[user_account.user_account_id] = user_account
        self.password_hashes[user_account.user_account_id] = password_hash

    def lock_employee_account(self, employee_account_id: UUID) -> UserAccount | None:
        account = self.accounts.get(employee_account_id)
        return account if account is not None and account.account_type is AccountType.TENANT_EMPLOYEE else None

    def save_employee_account_activity(self, employee_account_id: UUID, is_active: bool) -> None:
        self.accounts[employee_account_id] = replace(self.accounts[employee_account_id], is_active=is_active)

    def save_employee_account(self, employee_account: UserAccount) -> None:
        current = self.accounts[employee_account.user_account_id]
        self.accounts[employee_account.user_account_id] = replace(
            current, display_name=employee_account.display_name, department_id=employee_account.department_id,
            preferred_language=employee_account.preferred_language, role_id=employee_account.role_id,
        )

    def save_profile(self, user_account_id: UUID, display_name: str, phone_number: str | None,
                     preferred_language: InterfaceLanguage) -> UserAccount:
        account = replace(self.accounts[user_account_id], display_name=display_name, phone_number=phone_number,
                          preferred_language=preferred_language)
        self.accounts[user_account_id] = account
        return account

    def replace_password(self, user_account_id: UUID, expected_password_version: int, new_password_hash: str) -> bool:
        account = self.accounts.get(user_account_id)
        if account is None or account.password_version != expected_password_version:
            return False
        self.accounts[user_account_id] = replace(account, password_version=account.password_version + 1)
        self.password_hashes[user_account_id] = new_password_hash
        return True

    def find_active_user_account(self, user_account_id: UUID) -> UserAccount | None:
        account = self.accounts.get(user_account_id)
        return account if account is not None and account.is_active else None

    def list_active_employee_accounts(self) -> list[UserAccount]:
        return self._active_accounts_of_type(AccountType.TENANT_EMPLOYEE)

    def list_employee_accounts(self, include_inactive: bool) -> list[UserAccount]:
        return sorted(
            (account for account in self.accounts.values()
             if account.account_type is AccountType.TENANT_EMPLOYEE and (include_inactive or account.is_active)),
            key=lambda account: account.display_name,
        )

    def list_active_tenant_admin_accounts(self) -> list[UserAccount]:
        return self._active_accounts_of_type(AccountType.TENANT_ADMIN)

    def _active_accounts_of_type(self, account_type: AccountType) -> list[UserAccount]:
        return sorted(
            (account for account in self.accounts.values() if account.is_active and account.account_type is account_type),
            key=lambda account: account.display_name,
        )


class InMemoryPermissionDelegationRepository:
    def __init__(self) -> None:
        self.delegations: dict[UUID, PermissionDelegation] = {}

    def delegated_permission_codes_of(self, account_id: UUID) -> frozenset[PermissionCode]:
        return frozenset(item.permission_code for item in self.delegations.values() if item.delegate_account_id == account_id)

    def list_permission_delegations(self) -> list[PermissionDelegation]:
        return sorted(self.delegations.values(), key=lambda item: item.granted_at)

    def find_permission_delegation(self, permission_delegation_id: UUID) -> PermissionDelegation | None:
        return self.delegations.get(permission_delegation_id)

    def add_permission_delegation(self, permission_delegation: PermissionDelegation) -> None:
        self.delegations[permission_delegation.permission_delegation_id] = permission_delegation

    def remove_permission_delegations_of(self, account_id: UUID) -> list[PermissionCode]:
        removed = [item for item in self.delegations.values() if item.delegate_account_id == account_id]
        for item in removed:
            del self.delegations[item.permission_delegation_id]
        return sorted(item.permission_code for item in removed)

    def remove_permission_delegation(self, permission_delegation_id: UUID) -> None:
        self.delegations.pop(permission_delegation_id, None)
