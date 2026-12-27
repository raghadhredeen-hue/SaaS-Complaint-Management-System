"""`AccountPermissionCodes`: what an account may do, read again on every request and at login.

- A tenant admin holds every permission; a customer holds the customer's.
- An employee holds the permissions of their role (FR-07), chosen among the employee's own, plus
  the codes the tenant admin delegated to them (`permission_delegations`, FR-36).

The rule itself is `permission_codes_for` (`permission_catalog.py`); this class only reads the
role's codes and the delegated codes for it.
"""

from core_service.authentication.account_type import AccountType
from core_service.authentication.permission_catalog import PermissionCode, permission_codes_for
from core_service.authentication.user_accounts.user_account import UserAccount
from core_service.repositories.authentication.permission_delegation_repository_protocols import (
    DelegatedPermissionCodeReader,
)
from core_service.repositories.authentication.role_repository_protocols import RolePermissionCodeReader


class AccountPermissionCodes:
    def __init__(
        self,
        delegated_permission_code_reader: DelegatedPermissionCodeReader,
        role_permission_code_reader: RolePermissionCodeReader,
    ) -> None:
        self._delegated_reader = delegated_permission_code_reader
        self._role_reader = role_permission_code_reader

    def of(self, user_account: UserAccount) -> frozenset[PermissionCode]:
        if user_account.account_type is not AccountType.TENANT_EMPLOYEE:
            return permission_codes_for(user_account.account_type)
        role_codes = (
            self._role_reader.permission_codes_of_role(user_account.role_id)
            if user_account.role_id is not None
            else frozenset()
        )
        return permission_codes_for(
            user_account.account_type,
            self._delegated_reader.delegated_permission_codes_of(user_account.user_account_id),
            role_codes,
        )
