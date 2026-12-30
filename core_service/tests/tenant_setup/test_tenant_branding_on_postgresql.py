"""The organization's look on PostgreSQL (FR-04, TEST_POSTGRESQL_ADMIN_URL; skipped otherwise).

- Every tenant database has the one branding row, empty: the platform's look.
- A change and its audit entry (naming no complaint) are saved together; the database keeps the colour's
  form and a logo's type with its id.
- A new logo's address is the organization's own, in its emails too.
"""

import io
from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def _settings():
    from core_service.application_settings import ApplicationSettings

    return ApplicationSettings(
        "unused", "unused/{database_name}", "unused-signing-key-of-32-characters!",
        customer_portal_url_template="https://{tenant_slug}.complaints.example",
    )


def _dispatcher_of_a_real_unit_of_work(session, settings):
    """The same reactions as a request: audit log, email outbox and (here disabled) publishing."""
    from message_broker import DisabledIntegrationEventPublisher

    from core_service.application_factory import domain_event_subscriptions_factory
    from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
    from core_service.tenant_resolver.resolved_tenant import ResolvedTenant

    build = domain_event_subscriptions_factory(settings, DisabledIntegrationEventPublisher())
    return DomainEventDispatcher(build(session, ResolvedTenant(uuid4(), "north-telecom", "unused", "North Telecom")))


def test_a_new_tenant_has_the_platform_s_look(tenant_database_session) -> None:
    from core_service.tenant_setup.tenant_branding import TenantBranding
    from core_service.repositories.tenant_setup.tenant_branding_repository import SqlAlchemyTenantBrandingRepository

    stored = SqlAlchemyTenantBrandingRepository(tenant_database_session).get_tenant_branding()

    assert stored.branding == TenantBranding() and stored.revised_at is None


def test_a_change_is_saved_with_its_audit_entry_and_the_emails_show_the_logo(tenant_database_session, tmp_path) -> None:
    from sqlalchemy import text

    from core_service.authentication.account_type import AccountType
    from core_service.authentication.authenticated_account import AuthenticatedAccount
    from core_service.authentication.authentication_domain_events import CustomerRegistered
    from core_service.authentication.permission_catalog import permission_codes_for
    from core_service.authentication.user_accounts.user_account import InterfaceLanguage
    from core_service.tenant_file_storage.local_volume_tenant_file_storage import LocalVolumeTenantFileStorage
    from core_service.tenant_setup.tenant_branding_management import TenantBrandingManagement
    from core_service.repositories.tenant_setup.tenant_branding_repository import SqlAlchemyTenantBrandingRepository
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    admin = add_test_account(session, AccountType.TENANT_ADMIN)
    account = AuthenticatedAccount(admin.user_account_id, AccountType.TENANT_ADMIN, permission_codes_for(AccountType.TENANT_ADMIN), None)
    settings = _settings()
    dispatcher = _dispatcher_of_a_real_unit_of_work(session, settings)
    management = TenantBrandingManagement(
        SqlAlchemyTenantBrandingRepository(session), LocalVolumeTenantFileStorage(str(tmp_path), uuid4()), dispatcher
    )

    management.set_brand_color(account, "#1e3a8a")
    logo = management.replace_logo(account, io.BytesIO(PNG)).logo
    dispatcher.dispatch(CustomerRegistered(uuid4(), "new.customer@example.test", "زبون", InterfaceLanguage.ARABIC))

    stored = SqlAlchemyTenantBrandingRepository(session).get_tenant_branding()
    assert (stored.branding.brand_color, stored.branding.logo, stored.revised_by_account_id) == ("#1E3A8A", logo, admin.user_account_id)
    entries = session.execute(text(
        "SELECT complaint_id, action_details FROM audit_log_entries WHERE audit_log_action = 'tenant_branding_revised' "
        "ORDER BY performed_at"
    )).all()
    assert [(row.complaint_id, row.action_details) for row in entries] == [
        (None, {"brand_color": "#1E3A8A"}), (None, {"logo_id": str(logo.logo_id)}),
    ]
    welcome = session.execute(text(
        "SELECT html_body FROM email_notification_deliveries WHERE recipient_address = 'new.customer@example.test'"
    )).scalar_one()
    assert (
        f'src="https://north-telecom.complaints.example/api/v1/public/tenants/north-telecom/logos/{logo.logo_id}"'
        in welcome
    )


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [
        ("UPDATE tenant_branding SET brand_color = '#1e3a8a'", "tenant_branding_brand_color_format"),
        ("UPDATE tenant_branding SET logo_id = gen_random_uuid()", "tenant_branding_logo_has_a_type"),
        ("INSERT INTO tenant_branding (tenant_branding_id) VALUES (2)", "tenant_branding_single_row"),
    ],
    ids=["lowercase_colour", "logo_without_type", "second_row"],
)
def test_the_database_keeps_the_rules(tenant_database_session, statement, constraint) -> None:
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError, match=constraint), tenant_database_session.begin_nested():
        tenant_database_session.execute(text(statement))
