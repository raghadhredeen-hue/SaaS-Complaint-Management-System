"""The platform's tenants (FR-01).

- The super admin creates a tenant: active at once, with its first tenant admin, who is emailed a
  "set your password" link valid 72 hours.
- An organization registers itself: its tenant admin chooses their password, and the tenant waits
  for the super admin's approval.
- The address is checked and unique, and never changes; the status changes only along the allowed
  paths, and approving emails the tenant admins.
"""

from dataclasses import replace
from datetime import timedelta
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import pytest

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import EmailAddressInvalid
from core_service.authentication.password_hashing import password_matches
from core_service.authentication.password_reset_token_issuance import PasswordResetTokenIssuance
from core_service.authentication.user_accounts.user_account import InterfaceLanguage
from core_service.email_delivery.email_template_rendering import EmailTemplateRendering
from core_service.notifications_and_audit.notification_email_composition import (
    NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY,
    NotificationEmailQueuing,
)
from core_service.platform_administration.platform_administration_domain_errors import (
    SubscriptionPlanNotFound,
    TenantAccessStatusChangeNotAllowed,
    TenantAccountNotFound,
    TenantProvisioningUnavailable,
)
from core_service.platform_administration.platform_administration_domain_events import (
    TenantAdminAccountInvited,
    TenantRegistrationApproved,
)
from core_service.platform_administration.platform_audit_log_entry import PlatformAction
from core_service.platform_administration.tenant_account_management import (
    FirstTenantAdmin,
    TenantAccountManagement,
    TenantCreationForm,
    TenantInitialLogo,
    TenantRegistrationForm,
)
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus, TenantRegistrationSource
from core_service.tenant_resolver.tenant_resolver_domain_errors import TenantSlugInvalid, TenantSlugTaken
from core_service.tests.in_memory_repositories.in_memory_email_notification_delivery_repository import (
    InMemoryEmailNotificationDeliveryRepository,
)
from core_service.tests.in_memory_repositories.in_memory_platform_repositories import (
    InMemoryPlatformAuditLog,
    InMemorySubscriptionPlans,
    InMemoryTenantDirectory,
    InMemoryTenants,
    entry,
)

SIGNING_KEY = "test-signing-key-with-at-least-32-characters"
ACTIVE, SUSPENDED, PENDING = TenantAccessStatus.ACTIVE, TenantAccessStatus.SUSPENDED, TenantAccessStatus.PENDING_APPROVAL
ADMIN = FirstTenantAdmin("  خالد   العلي ", " khaled@north-university.example ", InterfaceLanguage.ENGLISH)
OWNER_ID = uuid4()


class Bench:
    def __init__(self, entries=(), can_provision: bool = True) -> None:
        self.plans = InMemorySubscriptionPlans()
        self.directory = InMemoryTenantDirectory(list(entries), self.plans)
        self.log = InMemoryPlatformAuditLog()
        self.tenants = InMemoryTenants()
        self.platform_outbox = InMemoryEmailNotificationDeliveryRepository()
        self.invitation_tokens = PasswordResetTokenIssuance(SIGNING_KEY, timedelta(hours=72))
        self.management = TenantAccountManagement(
            self.directory,
            self.tenants if can_provision else None,
            self.tenants.unit_of_work,
            lambda session: session,  # the in-memory unit of work's session is the tenant's account repository
            self.invitation_tokens,
            lambda slug, token: f"https://{slug}.example/password-reset/confirm?token={token}&welcome=1",
            self.plans,
            self.log,
            NotificationEmailQueuing(self.platform_outbox, EmailTemplateRendering([NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY])),
            lambda session: session,  # the in-memory unit of work's session reads the tenant admins too
            self.tenants.dropped_database_names.append,
        )

    def create(self, **changes):
        values = {"display_name": " جامعة   الشمال ", "tenant_slug": " North-University ", "tenant_admin": ADMIN}
        return self.management.create_tenant(TenantCreationForm(**{**values, **changes}), OWNER_ID)

    def register(self, **changes):
        values = {"display_name": "مستشفى الأمل", "tenant_slug": "al-amal-hospital",
                  "tenant_admin": FirstTenantAdmin("سارة", "sara@al-amal.example", InterfaceLanguage.ARABIC),
                  "password": "amal-pass-1"}
        return self.management.register_tenant(TenantRegistrationForm(**{**values, **changes}))


def test_a_tenant_the_super_admin_creates_is_active_and_its_admin_gets_a_link_valid_72_hours() -> None:
    bench = Bench()

    created = bench.create()

    assert (created.tenant_slug, created.display_name, created.access_status, created.registration_source) == (
        "north-university", "جامعة الشمال", ACTIVE, TenantRegistrationSource.SUPER_ADMIN
    )
    assert bench.directory.find_tenant_by_slug("north-university") == created
    [admin] = bench.tenants.accounts_of("north-university").accounts.values()
    assert (admin.email, admin.display_name, admin.account_type, admin.preferred_language, admin.is_active) == (
        "khaled@north-university.example", "خالد العلي", AccountType.TENANT_ADMIN, InterfaceLanguage.ENGLISH, True
    )
    [invited] = bench.tenants.events_by_slug["north-university"]
    assert isinstance(invited, TenantAdminAccountInvited)
    assert (invited.tenant_admin_account_id, invited.email, invited.link_lifetime_hours) == (
        admin.user_account_id, admin.email, 72
    )
    token = parse_qs(urlparse(invited.set_password_url).query)["token"][0]
    claims = bench.invitation_tokens.verify_password_reset_token(token)
    assert (claims.account_id, claims.tenant_id) == (admin.user_account_id, created.tenant_id)


def test_nobody_knows_the_first_password_of_a_created_tenant_admin() -> None:
    bench = Bench()
    bench.create()

    [password_hash] = bench.tenants.accounts_of("north-university").password_hashes.values()
    assert not any(password_matches(guess, password_hash) for guess in ("", "north-university", "password", "12345678"))


def test_a_tenant_that_registers_itself_waits_for_approval_with_the_password_its_admin_chose() -> None:
    bench = Bench()

    registered = bench.register()

    assert (registered.access_status, registered.registration_source) == (PENDING, TenantRegistrationSource.SELF_REGISTRATION)
    [admin] = bench.tenants.accounts_of("al-amal-hospital").accounts.values()
    [password_hash] = bench.tenants.accounts_of("al-amal-hospital").password_hashes.values()
    assert admin.account_type is AccountType.TENANT_ADMIN and password_matches("amal-pass-1", password_hash)
    assert bench.tenants.events_by_slug["al-amal-hospital"] == []  # no email until it is approved


@pytest.mark.parametrize("tenant_slug", ["ab", "9-north", "north_university", "north university", "north-", "a" * 41])
def test_an_invalid_address_creates_nothing(tenant_slug) -> None:
    bench = Bench()

    with pytest.raises(TenantSlugInvalid):
        bench.create(tenant_slug=tenant_slug)

    assert bench.tenants.provisioned == [] and bench.directory.entries == {}


def test_a_taken_address_or_an_invalid_admin_email_creates_nothing() -> None:
    bench = Bench([entry("north-university", ACTIVE)])

    with pytest.raises(TenantSlugTaken):
        bench.register(tenant_slug="NORTH-university")
    with pytest.raises(EmailAddressInvalid):
        bench.create(tenant_slug="other-university", tenant_admin=replace(ADMIN, email="khaled-at-north"))

    assert bench.tenants.provisioned == []


def test_two_organizations_may_have_the_same_registered_name() -> None:
    bench = Bench()

    first = bench.create(display_name="جهة موحدة", tenant_slug="first-organization")
    second = bench.create(display_name="جهة موحدة", tenant_slug="second-organization")

    assert first.display_name == second.display_name == "جهة موحدة"
    assert first.tenant_slug != second.tenant_slug


def test_an_initial_logo_is_optional_and_is_passed_to_provisioning() -> None:
    bench = Bench()
    logo = TenantInitialLogo(b"\x89PNG\r\n\x1a\nlogo", "organization.png")

    created = bench.create(initial_logo=logo)

    assert created.tenant_slug == "north-university"
    assert bench.tenants.provisioned[-1]["initial_logo"] == logo


def test_without_a_postgresql_admin_url_no_tenant_can_be_created() -> None:
    bench = Bench(can_provision=False)

    with pytest.raises(TenantProvisioningUnavailable):
        bench.create()
    with pytest.raises(TenantProvisioningUnavailable):
        bench.register()


def test_a_failure_while_adding_the_tenant_admin_registers_nothing_and_drops_the_database() -> None:
    bench = Bench()
    bench.tenants.fail_while_adding_first_accounts = True

    with pytest.raises(RuntimeError):
        bench.create()

    assert bench.directory.entries == {} and bench.tenants.dropped_database_names == ["tenant_north_university"]


def test_the_list_shows_the_tenants_waiting_for_approval_first_then_by_name() -> None:
    bench = Bench([entry("zeta", ACTIVE, "Zeta"), entry("new-clinic", PENDING, "New clinic"), entry("alpha", SUSPENDED, "alpha")])

    assert [item.tenant_slug for item in bench.management.list_tenants()] == ["new-clinic", "alpha", "zeta"]


def test_approving_a_pending_tenant_activates_it_and_emails_its_admins() -> None:
    bench = Bench()
    registered = bench.register()

    approved = bench.management.revise_tenant(registered.tenant_id, {"access_status": ACTIVE}, OWNER_ID)

    assert approved.access_status is ACTIVE and bench.directory.locked_tenant_ids == [registered.tenant_id]
    assert bench.tenants.events_by_slug["al-amal-hospital"] == [TenantRegistrationApproved(registered.tenant_id)]


@pytest.mark.parametrize(
    ("current", "requested"),
    [(ACTIVE, SUSPENDED), (SUSPENDED, ACTIVE), (PENDING, ACTIVE)],
    ids=["suspend", "reactivate", "approve"],
)
def test_the_allowed_status_changes(current, requested) -> None:
    tenant = entry("north-telecom", current)
    bench = Bench([tenant])

    assert bench.management.revise_tenant(tenant.tenant_id, {"access_status": requested}, OWNER_ID).access_status is requested


@pytest.mark.parametrize(
    ("current", "requested"),
    [(PENDING, SUSPENDED), (SUSPENDED, PENDING), (ACTIVE, PENDING), (ACTIVE, TenantAccessStatus.SUBSCRIPTION_EXPIRED)],
    ids=["suspend_a_pending_one", "back_to_pending", "active_to_pending", "expire_by_hand"],
)
def test_any_other_status_change_is_refused(current, requested) -> None:
    tenant = entry("north-telecom", current)
    bench = Bench([tenant])

    with pytest.raises(TenantAccessStatusChangeNotAllowed) as refused:
        bench.management.revise_tenant(tenant.tenant_id, {"access_status": requested}, OWNER_ID)

    assert refused.value.details == {"current_status": current.value, "requested_status": requested.value}
    assert bench.directory.entries[tenant.tenant_id].access_status is current


def test_renaming_keeps_the_status_and_reactivating_sends_no_approval_email() -> None:
    tenant = entry("south-bank", SUSPENDED, "South")
    bench = Bench([tenant])

    revised = bench.management.revise_tenant(tenant.tenant_id, {"display_name": "  South   Bank ", "access_status": ACTIVE}, OWNER_ID)

    assert (revised.display_name, revised.access_status, revised.tenant_slug) == ("South Bank", ACTIVE, "south-bank")
    assert bench.tenants.events_by_slug == {}


def test_an_unknown_tenant_is_not_found() -> None:
    with pytest.raises(TenantAccountNotFound):
        Bench().management.revise_tenant(uuid4(), {"display_name": "x"}, OWNER_ID)


def test_a_new_tenant_gets_the_default_plan() -> None:
    bench = Bench()
    assert bench.create().subscription_plan_id == bench.plans.default_plan().subscription_plan_id
    assert bench.register().subscription_plan_id == bench.plans.default_plan().subscription_plan_id


def test_the_super_admin_moves_a_tenant_to_another_plan() -> None:
    from core_service.subscription_limits.subscription_plan import SubscriptionPlan, SubscriptionPlanLimit

    bench = Bench()
    tenant = bench.create()
    advanced = SubscriptionPlan(uuid4(), "المتقدمة", "Advanced", SubscriptionPlanLimit(50, 3000))
    bench.plans.add_plan(advanced)
    moved = bench.management.revise_tenant(tenant.tenant_id, {"subscription_plan_id": advanced.subscription_plan_id}, OWNER_ID)
    assert moved.subscription_plan_id == advanced.subscription_plan_id
    assert bench.log.entries[-1].platform_action is PlatformAction.TENANT_SUBSCRIPTION_PLAN_CHANGED
    assert bench.log.entries[-1].action_details["after"] == {"name_ar": "المتقدمة", "name_en": "Advanced"}


def test_moving_a_tenant_to_a_missing_plan_is_refused() -> None:
    bench = Bench()
    tenant = bench.create()
    with pytest.raises(SubscriptionPlanNotFound):
        bench.management.revise_tenant(tenant.tenant_id, {"subscription_plan_id": uuid4()}, OWNER_ID)


def test_renaming_and_suspending_in_one_request_are_two_log_entries() -> None:
    bench = Bench()
    tenant = bench.create()
    bench.management.revise_tenant(tenant.tenant_id, {"display_name": "جامعة الجنوب", "access_status": SUSPENDED}, OWNER_ID)
    assert bench.log.actions()[-2:] == [PlatformAction.TENANT_RENAMED, PlatformAction.TENANT_SUSPENDED]
    assert bench.log.entries[-2].action_details == {
        "tenant_slug": "north-university", "before": "جامعة الشمال", "after": "جامعة الجنوب"}


def test_creating_approving_and_reactivating_are_logged_with_the_name_and_address() -> None:
    bench = Bench()
    created = bench.create()
    registered = bench.register()
    bench.management.revise_tenant(registered.tenant_id, {"access_status": ACTIVE}, OWNER_ID)
    bench.management.revise_tenant(created.tenant_id, {"access_status": SUSPENDED}, OWNER_ID)
    bench.management.revise_tenant(created.tenant_id, {"access_status": ACTIVE}, OWNER_ID)
    assert bench.log.actions() == [
        PlatformAction.TENANT_CREATED, PlatformAction.TENANT_REGISTRATION_APPROVED,
        PlatformAction.TENANT_SUSPENDED, PlatformAction.TENANT_REACTIVATED,
    ]
    assert bench.log.entries[1].action_details == {"tenant_display_name": "مستشفى الأمل", "tenant_slug": "al-amal-hospital"}
    assert {entry.performed_by_super_admin_account_id for entry in bench.log.entries} == {OWNER_ID}
    assert bench.log.entries[0].tenant_id == created.tenant_id


def test_a_refused_change_is_not_logged() -> None:
    bench = Bench()
    tenant = bench.create()
    with pytest.raises(TenantAccessStatusChangeNotAllowed):
        bench.management.revise_tenant(tenant.tenant_id, {"access_status": PENDING}, OWNER_ID)
    assert bench.log.actions() == [PlatformAction.TENANT_CREATED]


def test_only_a_pending_registration_can_be_rejected() -> None:
    bench = Bench()
    registered = bench.register()
    bench.management.revise_tenant(registered.tenant_id, {"access_status": ACTIVE}, OWNER_ID)  # approved a moment ago
    with pytest.raises(TenantAccessStatusChangeNotAllowed):
        bench.management.reject_tenant_registration(registered.tenant_id, "سبب", OWNER_ID)
    assert bench.directory.find_tenant_by_id(registered.tenant_id) is not None
    assert bench.platform_outbox.deliveries == {} and bench.tenants.dropped_database_names == []


@pytest.mark.parametrize("reason", ["", "   ", "x" * 501])
def test_the_reason_is_required_and_at_most_500_characters(reason) -> None:
    from core_service.platform_administration.platform_administration_domain_errors import RejectionReasonInvalid

    bench = Bench()
    registered = bench.register()
    with pytest.raises(RejectionReasonInvalid):
        bench.management.reject_tenant_registration(registered.tenant_id, reason, OWNER_ID)
    assert bench.directory.find_tenant_by_id(registered.tenant_id) is not None


def test_rejection_queues_the_email_logs_it_and_forgets_the_tenant() -> None:
    bench = Bench()
    registered = bench.register()
    database_name = bench.management.reject_tenant_registration(registered.tenant_id, "  لم نتحقق <b>منكم</b> ", OWNER_ID)

    assert database_name == registered.database_name
    assert bench.directory.find_tenant_by_id(registered.tenant_id) is None
    [stored] = bench.platform_outbox.deliveries.values()
    queued = stored.queued
    assert (queued.recipient_address, queued.email_subject) == ("sara@al-amal.example", "لم يُقبل طلب تسجيل مستشفى الأمل")
    assert "لم نتحقق &lt;b&gt;منكم&lt;/b&gt;" in queued.html_body and "تسجيل الجهة من جديد" in queued.html_body
    entry = bench.log.entries[-1]
    assert entry.platform_action is PlatformAction.TENANT_REGISTRATION_REJECTED
    assert entry.action_details == {
        "tenant_display_name": "مستشفى الأمل", "tenant_slug": "al-amal-hospital",
        "tenant_admin_display_name": "سارة", "tenant_admin_email": "sara@al-amal.example",
        "reason": "لم نتحقق <b>منكم</b>",
    }


def test_the_rejected_database_is_dropped_after_the_directory_change() -> None:
    bench = Bench()
    registered = bench.register()
    database_name = bench.management.reject_tenant_registration(registered.tenant_id, "سبب", OWNER_ID)
    assert bench.tenants.dropped_database_names == []  # not before the directory transaction commits
    bench.management.drop_rejected_tenant_database(database_name)
    assert bench.tenants.dropped_database_names == [database_name]


def test_a_failed_drop_is_logged_not_raised(caplog) -> None:
    bench = Bench()

    def failing_drop(_name):
        raise RuntimeError("database in use")

    bench.management._drop_tenant_database = failing_drop
    bench.management.drop_rejected_tenant_database("tenant_gone")
    assert "tenant_gone" in caplog.text
