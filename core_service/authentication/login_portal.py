"""The organization's login pages (FR-25): each accepts its own accounts.

Customers log in on `/login/{tenant}`, employees on `/login/{tenant}/employee`, the tenant admin on
`/login/{tenant}/admin`. The page names itself in the login request; a verified account of another type is refused
with the page it belongs to. This guides each person to their page; the password stays the barrier.
"""

from enum import StrEnum

from core_service.authentication.account_type import AccountType


class LoginPortal(StrEnum):
    CUSTOMERS = "customers"
    EMPLOYEES = "employees"
    TENANT_ADMIN = "tenant_admin"


_PORTAL_OF_ACCOUNT_TYPE = {
    AccountType.CUSTOMER: LoginPortal.CUSTOMERS,
    AccountType.TENANT_EMPLOYEE: LoginPortal.EMPLOYEES,
    AccountType.TENANT_ADMIN: LoginPortal.TENANT_ADMIN,
}


def login_portal_of(account_type: AccountType) -> LoginPortal:
    """The login page where accounts of this type log in."""
    return _PORTAL_OF_ACCOUNT_TYPE[account_type]
