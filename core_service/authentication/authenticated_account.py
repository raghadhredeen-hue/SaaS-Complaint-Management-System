"""`AuthenticatedAccount`: who is calling. Plain data, no FastAPI, so any rule can use it.

`department_id` is the employee's department (None for a tenant admin, a customer, or an
employee not placed in a department yet).
"""

from dataclasses import dataclass
from uuid import UUID

from core_service.authentication.account_type import AccountType
from core_service.authentication.permission_catalog import PermissionCode


@dataclass(frozen=True, slots=True)
class AuthenticatedAccount:
    account_id: UUID
    account_type: AccountType
    permission_codes: frozenset[PermissionCode]
    department_id: UUID | None = None

    @property
    def is_customer(self) -> bool:
        return self.account_type is AccountType.CUSTOMER

    @property
    def is_tenant_employee(self) -> bool:
        return self.account_type is AccountType.TENANT_EMPLOYEE

    def has_permission(self, permission_code: PermissionCode) -> bool:
        return permission_code in self.permission_codes
