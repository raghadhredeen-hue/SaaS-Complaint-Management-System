"""Each login page accepts its own accounts (the organization's login pages): customers on the customers page,
employees on the employees page, the tenant admin on the admin page.

The refusal comes only after the password is verified, so it tells nothing to someone without the password; a
locked email stays locked on every page; and a refusal neither adds to nor clears the failed-attempt count.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import get_account_permission_codes, get_user_account_login
from core_service.authentication.authentication_domain_errors import (
    LoginPortalMismatch,
    LoginRefused,
    LoginTemporarilyLocked,
)
from core_service.authentication.login_attempt_limit import LoginAttemptLimit, NoLoginAttemptLimit
from core_service.authentication.login_portal import LoginPortal, login_portal_of
from core_service.authentication.user_account_login import UserAccountLogin
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
from core_service.platform_administration.platform_administration_dependencies import get_super_admin_login
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tests.authentication.test_login_and_access_token import CredentialsByEmail, _issuance
from core_service.tests.http_test_application import AuthenticatedAccountHolder, http_test_application
from core_service.tests.in_memory_repositories.in_memory_login_and_registration_records import InMemoryFailedLoginRecords

TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")
PORTAL_OF = {
    AccountType.CUSTOMER: LoginPortal.CUSTOMERS,
    AccountType.TENANT_EMPLOYEE: LoginPortal.EMPLOYEES,
    AccountType.TENANT_ADMIN: LoginPortal.TENANT_ADMIN,
}
MISMATCHES = [(account_type, portal) for account_type in PORTAL_OF for portal in LoginPortal if portal is not PORTAL_OF[account_type]]


def _account(account_type: AccountType) -> UserAccount:
    return UserAccount(uuid4(), "person@north.test", "Person", account_type, InterfaceLanguage.ARABIC, True)


def _login(account_type: AccountType, limit=None) -> UserAccountLogin:
    return UserAccountLogin(
        CredentialsByEmail((_account(account_type), "right-password")), _issuance(), limit or NoLoginAttemptLimit()
    )


@pytest.mark.parametrize("account_type", list(PORTAL_OF))
def test_each_account_logs_in_on_its_own_portal(account_type) -> None:
    result = _login(account_type).log_in("person@north.test", "right-password", TENANT.tenant_id, PORTAL_OF[account_type])

    assert result.user_account.account_type is account_type
    assert login_portal_of(account_type) is PORTAL_OF[account_type]


@pytest.mark.parametrize(("account_type", "portal"), MISMATCHES)
def test_an_account_on_another_portal_is_refused_naming_its_portal(account_type, portal) -> None:
    with pytest.raises(LoginPortalMismatch) as refusal:
        _login(account_type).log_in("person@north.test", "right-password", TENANT.tenant_id, portal)

    assert refusal.value.details == {"account_portal": PORTAL_OF[account_type].value}


@pytest.mark.parametrize("account_type", list(PORTAL_OF))
def test_without_a_portal_every_account_logs_in(account_type) -> None:
    assert _login(account_type).log_in("person@north.test", "right-password", TENANT.tenant_id).user_account


@pytest.mark.parametrize(("account_type", "portal"), MISMATCHES)
def test_a_wrong_password_on_another_portal_is_the_usual_refusal(account_type, portal) -> None:
    with pytest.raises(LoginRefused):
        _login(account_type).log_in("person@north.test", "wrong", TENANT.tenant_id, portal)


def _limited_login() -> UserAccountLogin:
    start = datetime(2026, 12, 25, 10, 0, tzinfo=UTC)
    return _login(AccountType.CUSTOMER, LoginAttemptLimit(InMemoryFailedLoginRecords(), lambda: start))


def _fail(login: UserAccountLogin, times: int) -> None:
    for _ in range(times):
        with pytest.raises(LoginRefused):
            login.log_in("person@north.test", "wrong", TENANT.tenant_id, LoginPortal.CUSTOMERS)


@pytest.mark.parametrize("portal", list(LoginPortal))
def test_a_locked_email_is_locked_on_every_portal(portal) -> None:
    login = _limited_login()
    _fail(login, 4)
    with pytest.raises(LoginTemporarilyLocked):
        login.log_in("person@north.test", "wrong", TENANT.tenant_id, LoginPortal.CUSTOMERS)

    with pytest.raises(LoginTemporarilyLocked):
        login.log_in("person@north.test", "right-password", TENANT.tenant_id, portal)


def test_a_portal_refusal_does_not_clear_the_failed_attempt_count() -> None:
    login = _limited_login()
    _fail(login, 4)
    with pytest.raises(LoginPortalMismatch):
        login.log_in("person@north.test", "right-password", TENANT.tenant_id, LoginPortal.EMPLOYEES)

    with pytest.raises(LoginTemporarilyLocked):  # the fifth failure in a row still locks
        login.log_in("person@north.test", "wrong", TENANT.tenant_id, LoginPortal.CUSTOMERS)


def test_a_portal_refusal_does_not_add_a_failed_attempt() -> None:
    login = _limited_login()
    _fail(login, 4)
    with pytest.raises(LoginPortalMismatch):
        login.log_in("person@north.test", "right-password", TENANT.tenant_id, LoginPortal.TENANT_ADMIN)

    assert login.log_in("person@north.test", "right-password", TENANT.tenant_id, LoginPortal.CUSTOMERS).user_account


class NoPermissionCodes:
    def of(self, account):
        return frozenset()


def _client(login: UserAccountLogin) -> TestClient:
    return TestClient(http_test_application(AuthenticatedAccountHolder(), {
        resolve_request_tenant: lambda: TENANT,
        get_user_account_login: lambda: login,
        get_account_permission_codes: lambda: NoPermissionCodes(),
        get_super_admin_login: lambda: None,
    }))


def test_over_http_the_portal_refusal_is_403_with_the_account_portal() -> None:
    client = _client(_login(AccountType.CUSTOMER))
    credentials = {"email": "person@north.test", "password": "right-password"}

    refused = client.post("/api/v1/auth/login", json={**credentials, "login_portal": "employees"})
    accepted = client.post("/api/v1/auth/login", json={**credentials, "login_portal": "customers"})
    without_portal = client.post("/api/v1/auth/login", json=credentials)

    assert refused.status_code == 403, refused.text
    assert (refused.json()["error_code"], refused.json()["details"]) == ("login_portal_mismatch", {"account_portal": "customers"})
    assert (accepted.status_code, without_portal.status_code) == (200, 200)


def test_an_unknown_portal_is_422() -> None:
    response = _client(_login(AccountType.CUSTOMER)).post(
        "/api/v1/auth/login", json={"email": "person@north.test", "password": "right-password", "login_portal": "staff"}
    )

    assert (response.status_code, response.json()["error_code"]) == (422, "request_invalid")


def test_the_platform_login_does_not_take_a_portal() -> None:
    response = _client(_login(AccountType.CUSTOMER)).post(
        "/api/v1/platform/auth/login",
        json={"email": "owner@platform.test", "password": "platform-pass-1", "login_portal": "customers"},
    )

    assert (response.status_code, response.json()["error_code"]) == (422, "request_invalid")
