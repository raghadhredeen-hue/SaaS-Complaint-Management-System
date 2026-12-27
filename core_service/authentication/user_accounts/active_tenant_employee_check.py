"""`ActiveTenantEmployeeCheck`: the one rule "only an active employee of this tenant" (FR-17, delegation).

Used before a complaint is assigned to an account and before a permission is
delegated to it. The tenant database holds only this tenant's accounts, so an
account found here belongs to the tenant.
"""

from uuid import UUID

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import AccountIsNotAnActiveTenantEmployee
from core_service.authentication.user_accounts.user_account import UserAccount
from core_service.repositories.authentication.user_account_repository_protocols import ActiveUserAccountReader


class ActiveTenantEmployeeCheck:
    def __init__(self, active_user_account_reader: ActiveUserAccountReader) -> None:
        self._active_user_account_reader = active_user_account_reader

    def ensure_active_tenant_employee(self, account_id: UUID) -> UserAccount:
        account = self._active_user_account_reader.find_active_user_account(account_id)
        if account is None or account.account_type is not AccountType.TENANT_EMPLOYEE:
            raise AccountIsNotAnActiveTenantEmployee(account_id)
        return account
