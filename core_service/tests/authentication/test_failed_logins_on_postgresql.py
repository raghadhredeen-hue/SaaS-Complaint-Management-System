"""Step 21 on PostgreSQL: the failed logins are kept in their own transaction, and counted once each when at the same time.

Runs on tenant databases provisioned for the test session (TEST_POSTGRESQL_ADMIN_URL); skipped without it.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import pytest

pytestmark = pytest.mark.requires_tenant_database

NOW = datetime(2026, 11, 25, 10, 0, tzinfo=UTC)


@pytest.fixture
def records(provisioned_tenant_database_urls):
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker

    from core_service.repositories.authentication.failed_login_repository import SqlAlchemyFailedLoginRecords
    from core_service.repositories.authentication.failed_login_tables import FailedLoginRow

    engine = create_engine(provisioned_tenant_database_urls[0])
    factory = sessionmaker(engine, expire_on_commit=False)
    yield SqlAlchemyFailedLoginRecords(factory, FailedLoginRow)
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM failed_logins"))
    engine.dispose()


def test_a_refused_login_keeps_its_count_although_the_request_rolls_back(records, tenant_database_session) -> None:
    from core_service.authentication.login_attempt_limit import LoginAttemptLimit, login_email_digest
    from core_service.authentication.user_account_login import UserAccountLogin
    from core_service.authentication.authentication_domain_errors import LoginRefused
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tests.authentication.test_login_and_access_token import _issuance

    login = UserAccountLogin(
        SqlAlchemyUserAccountRepository(tenant_database_session), _issuance(), LoginAttemptLimit(records, lambda: NOW)
    )

    with pytest.raises(LoginRefused):
        login.log_in("nobody@north.test", "wrong", None)
    tenant_database_session.rollback()  # what the request does when it answers 401

    assert records.find_failed_logins(login_email_digest("nobody@north.test")).failed_count == 1


def test_five_failures_at_the_same_time_lock_once_and_a_success_clears_them(records) -> None:
    digest = "d" * 64

    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda _: records.record_failed_login(digest, NOW), range(5)))

    assert sorted(result.failed_count for result in results) == [1, 2, 3, 4, 5]
    assert records.find_failed_logins(digest).locked_until is not None
    records.clear_failed_logins(digest)
    assert records.find_failed_logins(digest) is None
