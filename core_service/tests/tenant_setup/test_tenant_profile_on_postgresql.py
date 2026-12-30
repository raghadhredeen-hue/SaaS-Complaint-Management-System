"""The organization's profile on PostgreSQL (FR-08, TEST_POSTGRESQL_ADMIN_URL; skipped otherwise).

- Every tenant database has the profile row; a new tenant starts with its registered name.
- The profile and its audit entry are saved together, or not at all.
- A complaint action can never be recorded without its complaint.
"""

from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database


def _editor_of_a_real_unit_of_work(session):
    """The same reactions as a request: audit log, email outbox and (here disabled) publishing."""
    from message_broker import DisabledIntegrationEventPublisher

    from core_service.application_factory import domain_event_subscriptions_factory
    from core_service.application_settings import ApplicationSettings
    from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
    from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
    from core_service.tenant_setup.tenant_profile_editing import TenantProfileEditor
    from core_service.repositories.tenant_setup.tenant_profile_repository import SqlAlchemyTenantProfileRepository

    settings = ApplicationSettings("unused", "unused/{database_name}", "unused-signing-key-of-32-characters!")
    build = domain_event_subscriptions_factory(settings, DisabledIntegrationEventPublisher())
    dispatcher = DomainEventDispatcher(build(session, ResolvedTenant(uuid4(), "test-tenant", "unused", "Test Tenant")))
    return TenantProfileEditor(SqlAlchemyTenantProfileRepository(session), dispatcher)


def _profile_audit_entries(session):
    from sqlalchemy import text

    return session.execute(
        text("SELECT complaint_id, performed_by_account_id, action_details FROM audit_log_entries "
             "WHERE audit_log_action = 'tenant_profile_revised'")
    ).all()


def test_a_provisioned_tenant_starts_with_its_registered_name(tenant_database_session) -> None:
    from core_service.repositories.tenant_setup.tenant_profile_repository import SqlAlchemyTenantProfileRepository

    stored = SqlAlchemyTenantProfileRepository(tenant_database_session).get_tenant_profile()

    assert stored.profile.organization_name_ar == stored.profile.organization_name_en == "Test tenant"
    assert (stored.profile.contact_email, stored.revised_at, stored.revised_by_account_id) == (None, None, None)


def test_the_profile_and_its_audit_entry_are_saved_together_or_not_at_all(tenant_database_session) -> None:
    from core_service.authentication.account_type import AccountType
    from core_service.tenant_setup.tenant_profile import TenantProfile
    from core_service.repositories.tenant_setup.tenant_profile_repository import SqlAlchemyTenantProfileRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    admin = add_test_account(session, AccountType.TENANT_ADMIN, "مدير الجهة")
    session.commit()
    filled_in = TenantProfile("شركة الشمال", "North Telecom", "care@north.example", None, None, "24/7")

    _editor_of_a_real_unit_of_work(session).revise_tenant_profile(filled_in, admin.user_account_id)
    session.rollback()
    assert SqlAlchemyTenantProfileRepository(session).get_tenant_profile().profile.organization_name_ar == "Test tenant"
    assert _profile_audit_entries(session) == []

    _editor_of_a_real_unit_of_work(session).revise_tenant_profile(filled_in, admin.user_account_id)
    session.commit()
    stored = SqlAlchemyTenantProfileRepository(session).get_tenant_profile()
    assert (stored.profile, stored.revised_by_account_id) == (filled_in, admin.user_account_id)
    [(complaint_id, performed_by, details)] = _profile_audit_entries(session)
    assert (complaint_id, performed_by) == (None, admin.user_account_id)
    assert details == {
        "organization_name_ar": "شركة الشمال", "organization_name_en": "North Telecom",
        "contact_email": "care@north.example", "working_hours": "24/7",
    }


def test_a_complaint_action_without_its_complaint_is_refused(tenant_database_session) -> None:
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    savepoint = tenant_database_session.begin_nested()
    with pytest.raises(IntegrityError, match="audit_log_entries_complaint_actions_name_a_complaint"):
        tenant_database_session.execute(text(
            "INSERT INTO audit_log_entries (audit_log_entry_id, complaint_id, audit_log_action, performed_at, action_details) "
            "VALUES (gen_random_uuid(), NULL, 'complaint_assigned_to_employee', now(), '{}')"
        ))
    savepoint.rollback()
