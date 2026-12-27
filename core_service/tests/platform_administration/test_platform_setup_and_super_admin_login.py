"""The platform owner's account (FR-01): created once from the setup page, then it logs in with a platform
token that no tenant route accepts (and a tenant's token is no platform token)."""

from datetime import timedelta
from uuid import uuid4

import pytest

from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.authentication_domain_errors import (
    AuthenticationRequired,
    EmailAddressInvalid,
    LoginRefused,
)
from core_service.authentication.login_attempt_limit import NoLoginAttemptLimit
from core_service.authentication.password_hashing import password_matches
from core_service.authentication.super_admin_login import SuperAdminLogin
from core_service.platform_administration.platform_administration_domain_errors import PlatformAlreadySetUp
from core_service.platform_administration.platform_setup import PlatformSetup
from core_service.tests.in_memory_repositories.in_memory_platform_repositories import (
    InMemoryPlatformAuditLog,
    InMemorySuperAdminAccountRepository,
)

ISSUANCE = AccessTokenIssuance("test-signing-key-with-at-least-32-characters", timedelta(hours=1))


@pytest.fixture
def accounts() -> InMemorySuperAdminAccountRepository:
    return InMemorySuperAdminAccountRepository()


@pytest.fixture
def setup(accounts) -> PlatformSetup:
    return PlatformSetup(accounts, accounts, ISSUANCE, InMemoryPlatformAuditLog())


def test_the_setup_creates_the_first_super_admin_and_logs_them_in(setup, accounts) -> None:
    assert setup.is_open()

    result = setup.set_up_platform("  فريق   المنصة ", " owner@platform.test ", "platform-pass-1")

    [(account, password_hash)] = accounts.accounts.values()
    assert (account.display_name, account.email) == ("فريق المنصة", "owner@platform.test")
    assert password_matches("platform-pass-1", password_hash) and password_hash != "platform-pass-1"
    claims = ISSUANCE.verify_platform_access_token(result.access_token)
    assert (claims.super_admin_account_id, claims.password_version) == (account.super_admin_account_id, 1)
    assert not setup.is_open() and accounts.setup_lock_count == 1  # two setups at once run one after the other


def test_the_setup_works_once_only(setup, accounts) -> None:
    setup.set_up_platform("المالك", "owner@platform.test", "platform-pass-1")

    with pytest.raises(PlatformAlreadySetUp):
        setup.set_up_platform("دخيل", "intruder@platform.test", "intruder-pass-1")

    assert len(accounts.accounts) == 1


def test_the_setup_refuses_an_invalid_email(setup, accounts) -> None:
    with pytest.raises(EmailAddressInvalid):
        setup.set_up_platform("المالك", "owner-at-platform", "platform-pass-1")

    assert setup.is_open()


def test_the_super_admin_logs_in_with_any_letter_case_and_every_refusal_looks_the_same(setup, accounts) -> None:
    setup.set_up_platform("المالك", "owner@platform.test", "platform-pass-1")
    login = SuperAdminLogin(accounts, ISSUANCE, NoLoginAttemptLimit())

    result = login.log_in("OWNER@Platform.test", "platform-pass-1")

    assert result.super_admin_account.email == "owner@platform.test"
    for email, password in [("owner@platform.test", "wrong-pass-1"), ("nobody@platform.test", "platform-pass-1")]:
        with pytest.raises(LoginRefused):
            login.log_in(email, password)


def test_a_platform_token_is_not_a_tenant_token_and_the_other_way_round() -> None:
    platform_token = ISSUANCE.issue_platform_access_token(uuid4(), 1)
    tenant_token = ISSUANCE.issue_access_token(uuid4(), uuid4(), 1)

    with pytest.raises(AuthenticationRequired):
        ISSUANCE.verify_access_token(platform_token)
    with pytest.raises(AuthenticationRequired):
        ISSUANCE.verify_platform_access_token(tenant_token)


def test_five_wrong_passwords_in_a_row_lock_the_super_admin_s_logins_too(setup, accounts) -> None:
    """Step 21: the same rule as for tenant accounts, counted in the directory database."""
    from datetime import UTC, datetime

    from core_service.authentication.login_attempt_limit import LoginAttemptLimit
    from core_service.authentication.authentication_domain_errors import LoginTemporarilyLocked
    from core_service.tests.in_memory_repositories.in_memory_login_and_registration_records import InMemoryFailedLoginRecords

    setup.set_up_platform("Root", "root@platform.test", "root-password-1")
    login = SuperAdminLogin(accounts, ISSUANCE, LoginAttemptLimit(InMemoryFailedLoginRecords(), lambda: datetime(2026, 11, 25, tzinfo=UTC)))
    for _ in range(4):
        with pytest.raises(LoginRefused):
            login.log_in("root@platform.test", "wrong")

    with pytest.raises(LoginTemporarilyLocked):
        login.log_in("root@platform.test", "wrong")
    with pytest.raises(LoginTemporarilyLocked):
        login.log_in("root@platform.test", "root-password-1")
