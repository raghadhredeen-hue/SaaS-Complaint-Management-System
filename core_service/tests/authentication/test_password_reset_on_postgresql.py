"""Password recovery on PostgreSQL (FR-27, TEST_POSTGRESQL_ADMIN_URL; skipped otherwise).

- The new password and the raised version are written by one guarded statement:
  a second use of the same link changes nothing.
- The link email is queued in the outbox, for no complaint, in the same transaction.
- The request log keeps a digest per request, and its advisory lock works on PostgreSQL.
"""

from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database


def test_the_password_is_replaced_once_per_version(tenant_database_session) -> None:
    from core_service.authentication.account_type import AccountType
    from core_service.authentication.password_hashing import hash_password, password_matches
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    account = add_test_account(session, AccountType.CUSTOMER, "زبون", password="old-password")
    session.commit()
    accounts = SqlAlchemyUserAccountRepository(session)

    assert accounts.replace_password(account.user_account_id, 1, hash_password("new-password-1"))
    assert not accounts.replace_password(account.user_account_id, 1, hash_password("another-password"))
    session.commit()

    credentials = accounts.find_credentials_by_email(account.email)
    assert credentials.user_account.password_version == 2
    assert password_matches("new-password-1", credentials.password_hash)


def test_the_link_email_is_queued_for_no_complaint(tenant_database_session) -> None:
    from message_broker import DisabledIntegrationEventPublisher
    from sqlalchemy import text

    from core_service.application_factory import domain_event_subscriptions_factory
    from core_service.application_settings import ApplicationSettings
    from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
    from core_service.authentication.account_type import AccountType
    from core_service.authentication.password_reset import PasswordReset
    from core_service.repositories.authentication.password_reset_request_repository import (
        SqlAlchemyPasswordResetRequestRepository,
    )
    from core_service.authentication.password_reset_token_issuance import PasswordResetTokenIssuance
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    account = add_test_account(session, AccountType.CUSTOMER, "زبون")
    session.commit()
    settings = ApplicationSettings("unused", "unused/{database_name}", "unused-signing-key-of-32-characters!")
    tenant = ResolvedTenant(uuid4(), "test-tenant", "unused", "Test Tenant")
    dispatcher = DomainEventDispatcher(domain_event_subscriptions_factory(settings, DisabledIntegrationEventPublisher())(session, tenant))
    accounts = SqlAlchemyUserAccountRepository(session)
    password_reset = PasswordReset(
        accounts, accounts, accounts, SqlAlchemyPasswordResetRequestRepository(session),
        PasswordResetTokenIssuance(settings.access_token_signing_key), dispatcher,
        lambda token, portal: settings.password_reset_url(tenant.tenant_slug, token, portal),
    )

    password_reset.request_password_reset(account.email, tenant.tenant_id)
    session.commit()

    [(kind, complaint_id, recipient, body)] = session.execute(
        text("SELECT email_notification_kind, complaint_id, recipient_address, html_body FROM email_notification_deliveries")
    ).all()
    assert (kind, complaint_id, recipient) == ("password_reset_link", None, account.email)
    assert "/password-reset/confirm?tenant=test-tenant&amp;token=" in body


def test_the_request_log_counts_requests_per_digest(tenant_database_session) -> None:
    from datetime import UTC, datetime, timedelta

    from sqlalchemy import text

    from core_service.authentication.password_reset_request import (
        PasswordResetRequest,
        requested_email_digest,
    )
    from core_service.repositories.authentication.password_reset_request_repository import (
        SqlAlchemyPasswordResetRequestRepository,
    )

    session = tenant_database_session
    log = SqlAlchemyPasswordResetRequestRepository(session)
    digest, other = requested_email_digest("a@example.test"), requested_email_digest("b@example.test")
    now = datetime(2026, 11, 19, 20, 0, tzinfo=UTC)

    log.lock_requests_for(digest)
    for minutes in (0, 3, 9):
        log.record_request(PasswordResetRequest(uuid4(), digest, now + timedelta(minutes=minutes)))
    log.record_request(PasswordResetRequest(uuid4(), other, now + timedelta(minutes=30)))
    session.commit()

    assert log.latest_request_times(digest, 2) == [now + timedelta(minutes=9), now + timedelta(minutes=3)]
    assert session.execute(text("SELECT count(*) FROM password_reset_requests WHERE requested_email_digest LIKE '%@%'")).scalar() == 0
