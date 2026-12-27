"""Step 21 hardening of logins (FR-25): five wrong passwords in a row lock an email's logins for 15 minutes.

The lock holds even for the right password, says until when, and is the same for an unknown email, so it never
tells whether an account exists. A success clears the count; a long pause, or a lock that ended, starts a new one.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.authentication_dependencies import get_account_permission_codes, get_user_account_login
from core_service.authentication.authentication_domain_errors import LoginRefused, LoginTemporarilyLocked
from core_service.authentication.login_attempt_limit import (
    LOCK_DURATION,
    FailedLogins,
    LoginAttemptLimit,
    failed_logins_after_one_more,
)
from core_service.authentication.user_account_login import UserAccountLogin
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tests.authentication.test_login_and_access_token import CredentialsByEmail, _account, _issuance
from core_service.tests.http_test_application import AuthenticatedAccountHolder, http_test_application
from core_service.tests.in_memory_repositories.in_memory_login_and_registration_records import InMemoryFailedLoginRecords

START = datetime(2026, 11, 25, 10, 0, tzinfo=UTC)
TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")


class Clock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def login(clock) -> UserAccountLogin:
    limit = LoginAttemptLimit(InMemoryFailedLoginRecords(), clock)
    return UserAccountLogin(CredentialsByEmail((_account(), "right-password")), _issuance(), limit)


def _fail(login, times: int, email: str = "admin@north.test") -> None:
    for _ in range(times):
        with pytest.raises(LoginRefused):
            login.log_in(email, "wrong", TENANT.tenant_id)


def test_the_fifth_wrong_password_in_a_row_locks_the_email_for_15_minutes(login, clock) -> None:
    _fail(login, 4)

    with pytest.raises(LoginTemporarilyLocked) as locked:
        login.log_in("admin@north.test", "wrong", TENANT.tenant_id)

    assert locked.value.details == {"locked_until": (START + LOCK_DURATION).isoformat(), "retry_after_seconds": 900}


def test_the_lock_holds_even_for_the_right_password_until_it_ends(login, clock) -> None:
    _fail(login, 4)
    with pytest.raises(LoginTemporarilyLocked):
        login.log_in("admin@north.test", "wrong", TENANT.tenant_id)

    clock.now = START + timedelta(minutes=10)
    with pytest.raises(LoginTemporarilyLocked) as still_locked:
        login.log_in(" ADMIN@north.test ", "right-password", TENANT.tenant_id)
    assert still_locked.value.details["retry_after_seconds"] == 300

    clock.now = START + LOCK_DURATION + timedelta(seconds=1)
    assert login.log_in("admin@north.test", "right-password", TENANT.tenant_id).access_token


def test_a_success_clears_the_count(login) -> None:
    _fail(login, 4)
    login.log_in("admin@north.test", "right-password", TENANT.tenant_id)

    _fail(login, 4)  # four more are allowed again before the lock


def test_an_unknown_email_is_locked_the_same_way(login) -> None:
    _fail(login, 4, "nobody@north.test")

    with pytest.raises(LoginTemporarilyLocked):
        login.log_in("nobody@north.test", "anything", TENANT.tenant_id)


def test_the_count_starts_again_after_a_long_pause_and_after_a_lock() -> None:
    four_in_a_row = FailedLogins(4, START)
    after_a_pause = failed_logins_after_one_more(four_in_a_row, START + LOCK_DURATION)
    after_a_lock = failed_logins_after_one_more(FailedLogins(5, START, START + LOCK_DURATION), START + LOCK_DURATION)
    fifth = failed_logins_after_one_more(four_in_a_row, START + timedelta(minutes=14))

    assert (after_a_pause.failed_count, after_a_pause.locked_until) == (1, None)
    assert (after_a_lock.failed_count, after_a_lock.locked_until) == (1, None)
    assert (fifth.failed_count, fifth.locked_until) == (5, START + timedelta(minutes=14) + LOCK_DURATION)


def test_over_http_the_lock_answers_429_with_until_when(login) -> None:
    client = TestClient(http_test_application(AuthenticatedAccountHolder(), {
        resolve_request_tenant: lambda: TENANT,
        get_user_account_login: lambda: login,
        get_account_permission_codes: lambda: None,
    }))
    wrong = {"email": "admin@north.test", "password": "wrong"}

    answers = [client.post("/api/v1/auth/login", json=wrong) for _ in range(5)]

    assert [answer.status_code for answer in answers] == [401, 401, 401, 401, 429]
    assert answers[4].json()["error_code"] == "login_temporarily_locked"
    assert answers[4].json()["details"]["locked_until"] == (START + LOCK_DURATION).isoformat()
    right = client.post("/api/v1/auth/login", json={"email": "admin@north.test", "password": "right-password"})
    assert right.status_code == 429
