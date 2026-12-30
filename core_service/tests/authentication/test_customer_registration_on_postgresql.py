"""Customer registration and the own profile on PostgreSQL (FR-38, FR-26; TEST_POSTGRESQL_ADMIN_URL, skipped otherwise).

- Two registrations with one email, in any case, keep one account: the unique index refuses the second
  (`EmailAlreadyRegistered`), and the session can go on (the insert ran in a savepoint).
- The welcome email is queued in the outbox, for no complaint, in the transaction of the registration,
  in the organization's name.
- The phone number and the profile are saved.
"""

from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database


def test_a_second_account_with_the_same_email_is_refused_and_the_session_goes_on(tenant_database_session) -> None:
    from sqlalchemy import func, select

    from core_service.authentication.account_type import AccountType
    from core_service.authentication.authentication_domain_errors import EmailAlreadyRegistered
    from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.repositories.authentication.user_account_tables import UserAccountRow

    session = tenant_database_session
    accounts = SqlAlchemyUserAccountRepository(session)

    def customer(email: str) -> UserAccount:
        return UserAccount(uuid4(), email, "زبون", AccountType.CUSTOMER, InterfaceLanguage.ARABIC, True, phone_number="0944 123 456")

    accounts.add_user_account(customer("same@example.test"), "hash")
    with pytest.raises(EmailAlreadyRegistered):
        accounts.add_user_account(customer("SAME@Example.test"), "hash")
    accounts.add_user_account(customer("other@example.test"), "hash")
    session.commit()

    assert session.scalar(select(func.count()).select_from(UserAccountRow)) == 2
    assert accounts.find_credentials_by_email("same@example.test").user_account.phone_number == "0944 123 456"


def test_registration_queues_the_welcome_email_in_its_transaction(tenant_database_session) -> None:
    from datetime import timedelta

    from message_broker import DisabledIntegrationEventPublisher
    from sqlalchemy import text

    from core_service.application_factory import domain_event_subscriptions_factory
    from core_service.application_settings import ApplicationSettings
    from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
    from core_service.authentication.access_token_issuance import AccessTokenIssuance
    from core_service.authentication.user_accounts.customer_registration import (
        CustomerRegistration,
        CustomerRegistrationForm,
    )
    from core_service.authentication.user_accounts.user_account import InterfaceLanguage
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tenant_resolver.resolved_tenant import ResolvedTenant

    session = tenant_database_session
    settings = ApplicationSettings("unused", "unused/{database_name}", "unused-signing-key-of-32-characters!")
    tenant = ResolvedTenant(uuid4(), "test-tenant", "unused", "Name in the directory")
    dispatcher = DomainEventDispatcher(domain_event_subscriptions_factory(settings, DisabledIntegrationEventPublisher())(session, tenant))
    accounts = SqlAlchemyUserAccountRepository(session)
    registration = CustomerRegistration(
        accounts, accounts, AccessTokenIssuance(settings.access_token_signing_key, timedelta(hours=1)), dispatcher
    )

    registration.register_customer(
        CustomerRegistrationForm("سارة", "sara@example.test", "sara-password-1", InterfaceLanguage.ENGLISH), tenant.tenant_id
    )
    session.commit()

    [(kind, complaint_id, recipient, subject, body)] = session.execute(
        text("SELECT email_notification_kind, complaint_id, recipient_address, email_subject, html_body"
             " FROM email_notification_deliveries")
    ).all()
    assert (kind, complaint_id, recipient) == ("customer_registered", None, "sara@example.test")
    assert subject == "Welcome to Test tenant"  # the organization's name in its profile (FR-08)
    assert 'href="http://localhost:5173/my-complaints"' in body


def test_the_profile_is_saved(tenant_database_session) -> None:
    from core_service.authentication.account_type import AccountType
    from core_service.authentication.user_accounts.user_account import InterfaceLanguage
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    account = add_test_account(session, AccountType.TENANT_ADMIN, "مدير")
    session.commit()
    accounts = SqlAlchemyUserAccountRepository(session)

    accounts.save_profile(account.user_account_id, "مدير الشكاوى", "+963 11 222 3333", InterfaceLanguage.ENGLISH)
    session.commit()

    saved = accounts.find_active_user_account(account.user_account_id)
    assert (saved.display_name, saved.phone_number, saved.preferred_language) == (
        "مدير الشكاوى", "+963 11 222 3333", InterfaceLanguage.ENGLISH
    )
