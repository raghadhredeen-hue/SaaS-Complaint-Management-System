"""Platform administration end to end, through the real `create_app()` on real PostgreSQL (FR-01; TEST_POSTGRESQL_ADMIN_URL).

1. The setup page creates the first super admin once; the super admin logs in on the platform.
2. An organization registers itself: its database is created, nobody can log in to it (403 with
   its status), and the super admin sees it first in the list.
3. The super admin approves it: its tenant admin can log in, and the "now active" email is in the
   tenant's outbox. Suspending refuses the next request of an already logged-in account.
4. The super admin creates a tenant: active at once, its tenant admin's link is in its outbox and
   sets their password.
5. A provisioning that fails while adding the first accounts drops the new database again.

Sprint 3 (complaint submission): reading the platform log, which these tests also checked, returns with the logs
(Sprint 6); its entries are still written.
"""

from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database

SIGNING_KEY = "platform-test-signing-key-with-32-characters"


@pytest.fixture(scope="module")
def platform(postgresql_test_cluster):
    from fastapi.testclient import TestClient

    from core_service.application_factory import create_app
    from core_service.application_settings import ApplicationSettings
    from core_service.background_process_runtime import BackgroundProcessRuntime

    settings = ApplicationSettings(
        directory_database_url=postgresql_test_cluster.directory_database_url,
        tenant_database_url_template=postgresql_test_cluster.tenant_database_url_template,
        access_token_signing_key=SIGNING_KEY,
        postgresql_admin_url=postgresql_test_cluster.admin_url,
    )
    suffix = uuid4().hex[:8]
    from core_service.tests.database_fixtures.document_database import in_memory_document_database

    application = create_app(settings, tenant_document_database=in_memory_document_database())
    with TestClient(application) as client:
        yield {"client": client, "runtime": BackgroundProcessRuntime.from_settings(settings), "suffix": suffix,
               "cluster": postgresql_test_cluster}


@pytest.fixture(autouse=True)
def a_new_hour_of_registrations(platform):
    """Every test registers from the same test client: each starts with no registration counted (step 21)."""
    from sqlalchemy import text

    with platform["runtime"].directory_session_factory() as session, session.begin():
        session.execute(text("DELETE FROM registrations"))


def _forget_database_at_the_end(platform, tenant_slug: str) -> None:
    from core_service.tenant_setup.tenant_database_provisioning import tenant_database_name_for

    platform["cluster"].created_database_names.append(tenant_database_name_for(tenant_slug))


def _outbox_of(platform, tenant_slug: str) -> list[tuple]:
    from sqlalchemy import text

    tenant = next(item for item in _directory_entries(platform) if item.tenant_slug == tenant_slug)
    from core_service.tenant_resolver.resolved_tenant import ResolvedTenant

    resolved = ResolvedTenant(tenant.tenant_id, tenant.tenant_slug, tenant.database_name, tenant.display_name)
    with platform["runtime"].connection_pooler.session_for_tenant(resolved) as session:
        return session.execute(text(
            "SELECT email_notification_kind, recipient_address, email_subject, html_body FROM email_notification_deliveries"
        )).all()


def _directory_entries(platform):
    from core_service.repositories.directory_db.tenant_directory_repository import SqlAlchemyTenantDirectoryRepository

    with platform["runtime"].directory_session_factory() as session:
        return SqlAlchemyTenantDirectoryRepository(session).list_tenants()


def _super_admin_headers(platform) -> dict[str, str]:
    client = platform["client"]
    if client.get("/api/v1/platform/setup").json()["is_open"]:
        created = client.post("/api/v1/platform/setup", json={
            "display_name": "فريق المنصة", "email": "owner@platform.test", "password": "platform-pass-1"})
        assert created.status_code == 201, created.text
    login = client.post("/api/v1/platform/auth/login", json={"email": "owner@platform.test", "password": "platform-pass-1"})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_the_setup_works_once_and_the_super_admin_logs_in(platform) -> None:
    client = platform["client"]
    headers = _super_admin_headers(platform)

    again = client.post("/api/v1/platform/setup", json={"display_name": "x", "email": "x@x.test", "password": "xxxxxxxx"})

    assert (again.status_code, again.json()["error_code"]) == (409, "platform_already_set_up")
    assert client.get("/api/v1/platform/tenants", headers=headers).status_code == 200
    assert client.get("/api/v1/platform/tenants").status_code == 401


def test_a_registered_tenant_waits_for_approval_then_its_admin_logs_in_and_is_emailed(platform) -> None:
    client, slug = platform["client"], f"clinic-{platform['suffix']}"
    headers = _super_admin_headers(platform)

    registered = client.post("/api/v1/tenant-registrations", json={
        "display_name": "عيادة الأمل", "tenant_slug": slug, "tenant_admin_display_name": "سارة",
        "tenant_admin_email": "sara@clinic.test", "password": "clinic-pass-1", "tenant_admin_preferred_language": "ar"})
    _forget_database_at_the_end(platform, slug)
    credentials = {"email": "sara@clinic.test", "password": "clinic-pass-1"}
    before = client.post("/api/v1/auth/login", json=credentials, headers={"X-Tenant-Slug": slug})
    listed = client.get("/api/v1/platform/tenants", headers=headers).json()

    assert registered.status_code == 201, registered.text
    assert (before.status_code, before.json()) == (
        403, {"error_code": "tenant_access_refused", "details": {"access_status": "pending_approval"}})
    assert (listed[0]["tenant_slug"], listed[0]["access_status"], listed[0]["registration_source"]) == (
        slug, "pending_approval", "self_registration")

    approved = client.patch(f"/api/v1/platform/tenants/{listed[0]['tenant_id']}", json={"access_status": "active"}, headers=headers)
    after = client.post("/api/v1/auth/login", json=credentials, headers={"X-Tenant-Slug": slug})

    assert approved.json()["access_status"] == "active"
    assert after.status_code == 200 and after.json()["account_type"] == "tenant_admin"
    [(kind, recipient, subject, body)] = _outbox_of(platform, slug)
    assert (kind, recipient, subject) == ("tenant_registration_approved", "sara@clinic.test", "فُعّلت جهتك عيادة الأمل")
    assert f"/login/{slug}/admin" in body  # the approval email opens the tenant admin's login page

    tenant_headers = {"Authorization": f"Bearer {after.json()['access_token']}", "X-Tenant-Slug": slug}
    client.patch(f"/api/v1/platform/tenants/{listed[0]['tenant_id']}", json={"access_status": "suspended"}, headers=headers)
    refused = client.get("/api/v1/me", headers=tenant_headers)
    assert (refused.status_code, refused.json()["details"]) == (403, {"access_status": "suspended"})


def test_a_tenant_the_super_admin_creates_is_active_and_its_admin_sets_a_password_from_the_link(platform) -> None:
    from html import unescape
    from urllib.parse import parse_qs, urlparse

    client, slug = platform["client"], f"college-{platform['suffix']}"
    headers = _super_admin_headers(platform)

    created = client.post("/api/v1/platform/tenants", headers=headers, json={
        "display_name": "كلية الشمال", "tenant_slug": slug, "tenant_admin_display_name": "خالد",
        "tenant_admin_email": "khaled@college.test", "tenant_admin_preferred_language": "en"})
    _forget_database_at_the_end(platform, slug)

    assert created.status_code == 201, created.text
    assert (created.json()["access_status"], created.json()["registration_source"]) == ("active", "super_admin")
    [(kind, recipient, subject, body)] = _outbox_of(platform, slug)
    assert (kind, recipient, subject) == ("tenant_admin_account_invitation", "khaled@college.test", "كلية الشمال is ready: set your password")
    link = unescape(body.split('href="')[1].split('"')[0])
    token = parse_qs(urlparse(link).query)["token"][0]

    reset = client.post("/api/v1/auth/password-resets", json={"password_reset_token": token, "new_password": "college-pass-1"},
                        headers={"X-Tenant-Slug": slug})
    login = client.post("/api/v1/auth/login", json={"email": "khaled@college.test", "password": "college-pass-1"},
                        headers={"X-Tenant-Slug": slug})
    assert reset.status_code == 204, reset.text
    assert login.status_code == 200 and login.json()["account_type"] == "tenant_admin"


def test_a_failed_provisioning_drops_the_new_database_and_registers_nothing(platform) -> None:
    from sqlalchemy import create_engine, text

    from core_service.repositories.directory_db.tenant_directory_repository import SqlAlchemyTenantDirectoryRepository
    from core_service.tenant_setup.tenant_database_provisioning import TenantDatabaseProvisioning

    slug = f"broken-{platform['suffix']}"
    runtime = platform["runtime"]
    provisioning = TenantDatabaseProvisioning(platform["cluster"].admin_url, runtime.connection_pooler)

    def fail(_unit, _tenant):
        raise RuntimeError("the first account could not be added")

    with runtime.directory_session_factory() as session, session.begin():
        with pytest.raises(RuntimeError):
            provisioning.provision_tenant(slug, "Broken", SqlAlchemyTenantDirectoryRepository(session), add_first_accounts=fail)

    engine = create_engine(platform["cluster"].admin_url)
    try:
        with engine.connect() as connection:
            exists = connection.execute(text("SELECT count(*) FROM pg_database WHERE datname = :name"),
                                        {"name": f"tenant_{slug.replace('-', '_')}"}).scalar_one()
    finally:
        engine.dispose()
    assert exists == 0
    assert all(entry.tenant_slug != slug for entry in _directory_entries(platform))


def test_a_tenant_moved_to_another_plan_gets_its_limits_from_the_next_request(platform) -> None:
    client, slug = platform["client"], f"plans-{platform['suffix']}"
    headers = _super_admin_headers(platform)
    created = client.post("/api/v1/platform/tenants", headers=headers, json={
        "display_name": "خطط", "tenant_slug": slug, "tenant_admin_display_name": "منى",
        "tenant_admin_email": "mona@plans.test", "tenant_admin_preferred_language": "ar"})
    _forget_database_at_the_end(platform, slug)
    tenant_id = created.json()["tenant_id"]
    default_plan = next(plan for plan in client.get("/api/v1/platform/subscription-plans", headers=headers).json()
                        if plan["is_default"])
    assert created.json()["subscription_plan_id"] == default_plan["subscription_plan_id"]

    small = client.post("/api/v1/platform/subscription-plans", headers=headers, json={
        "name_ar": f"صغيرة {platform['suffix']}", "name_en": f"Small {platform['suffix']}",
        "max_active_employee_accounts": 3, "max_complaints_per_month": 2}).json()
    moved = client.patch(f"/api/v1/platform/tenants/{tenant_id}", headers=headers,
                         json={"subscription_plan_id": small["subscription_plan_id"]})
    assert moved.status_code == 200 and moved.json()["subscription_plan_id"] == small["subscription_plan_id"]
    from uuid import UUID
    from core_service.subscription_limits.subscription_plan import SubscriptionPlanLimit
    assert platform["runtime"].resolve_tenant(UUID(tenant_id)).subscription_plan_limit == SubscriptionPlanLimit(3, 2)

    client.patch(f"/api/v1/platform/subscription-plans/{small['subscription_plan_id']}", headers=headers,
                 json={"max_complaints_per_month": None})
    assert platform["runtime"].resolve_tenant(UUID(tenant_id)).subscription_plan_limit == SubscriptionPlanLimit(3, None)


def test_a_new_tenant_keeps_the_chosen_time_zone_without_a_revision_and_shows_it_publicly(platform) -> None:
    from sqlalchemy import text

    client, slug = platform["client"], f"berlin-{platform['suffix']}"
    created = client.post("/api/v1/platform/tenants", headers=_super_admin_headers(platform), json={
        "display_name": "برلين", "tenant_slug": slug, "tenant_admin_display_name": "يوسف",
        "tenant_admin_email": "yousef@berlin.test", "tenant_admin_preferred_language": "ar", "time_zone": "Europe/Berlin"})
    _forget_database_at_the_end(platform, slug)
    assert created.status_code == 201, created.text
    tenant = next(item for item in _directory_entries(platform) if item.tenant_slug == slug)
    from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
    resolved = ResolvedTenant(tenant.tenant_id, tenant.tenant_slug, tenant.database_name, tenant.display_name)
    with platform["runtime"].connection_pooler.session_for_tenant(resolved) as session:
        time_zone, revised_at = session.execute(text("SELECT time_zone, revised_at FROM tenant_profile")).one()
    assert (time_zone, revised_at) == ("Europe/Berlin", None)
    branding = client.get("/api/v1/public/tenant-branding", headers={"X-Tenant-Slug": slug})
    assert branding.json()["time_zone"] == "Europe/Berlin"


def test_an_unknown_time_zone_creates_no_tenant(platform) -> None:
    client, slug = platform["client"], f"nowhere-{platform['suffix']}"
    refused = client.post("/api/v1/tenant-registrations", json={
        "display_name": "لا مكان", "tenant_slug": slug, "tenant_admin_display_name": "س", "tenant_admin_email": "s@nowhere.test",
        "tenant_admin_preferred_language": "ar", "password": "nowhere-pass-1", "time_zone": "Not/AZone"})
    assert refused.status_code == 422 and refused.json()["error_code"] == "tenant_time_zone_unknown"
    assert all(item.tenant_slug != slug for item in _directory_entries(platform))


def test_migration_0016_gives_existing_tenants_damascus(postgresql_test_cluster) -> None:
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text

    from core_service.tenant_setup.tenant_schema_migration_runner import TENANT_MIGRATIONS_DIRECTORY

    database_url = postgresql_test_cluster.create_database(f"test_tenant_0016_{uuid4().hex[:8]}")
    config = Config()
    config.set_main_option("script_location", str(TENANT_MIGRATIONS_DIRECTORY))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, "0015")
    command.upgrade(config, "head")
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT time_zone FROM tenant_profile")).scalar_one() == "Asia/Damascus"
            assert connection.execute(text("SELECT count(*) FROM monthly_complaint_limit_notices")).scalar_one() == 0
    finally:
        engine.dispose()


def test_a_rejected_registration_frees_its_address_and_database_and_its_email_is_sent(platform) -> None:
    from sqlalchemy import create_engine, text

    from core_service.email_notification_delivery_entrypoint import send_due_platform_email_notifications

    client, slug = platform["client"], f"rejected-{platform['suffix']}"
    body = {"display_name": "عيادة جديدة", "tenant_slug": slug, "tenant_admin_display_name": "منى",
            "tenant_admin_email": "mona@rejected.test", "tenant_admin_preferred_language": "ar", "password": "clinic-pass-1"}
    assert client.post("/api/v1/tenant-registrations", json=body).status_code == 201
    _forget_database_at_the_end(platform, slug)
    tenant = next(item for item in _directory_entries(platform) if item.tenant_slug == slug)
    headers = _super_admin_headers(platform)

    rejected = client.post(f"/api/v1/platform/tenants/{tenant.tenant_id}/registration-rejection", headers=headers,
                           json={"reason": "لم نتحقق من الطلب"})
    assert rejected.status_code == 204, rejected.text
    assert all(item.tenant_slug != slug for item in _directory_entries(platform))
    admin_engine = create_engine(platform["cluster"].admin_url)
    try:
        with admin_engine.connect() as connection:
            assert connection.execute(text("SELECT count(*) FROM pg_database WHERE datname = :name"),
                                      {"name": tenant.database_name}).scalar_one() == 0
    finally:
        admin_engine.dispose()

    sent = []

    class RecordingSender:
        def send_email(self, recipient_address, email_subject, html_body) -> None:
            sent.append((recipient_address, email_subject))

    send_due_platform_email_notifications(platform["runtime"], RecordingSender())
    assert ("mona@rejected.test", "لم يُقبل طلب تسجيل عيادة جديدة") in sent
    assert client.post("/api/v1/tenant-registrations", json=body).status_code == 201  # the address is free again


def test_the_dashboard_counts_complaints_in_each_active_tenant_database(platform) -> None:
    """FR-03 on real databases: a new active tenant shows with its complaints; a pending one is registered, not active."""
    client, suffix = platform["client"], platform["suffix"]
    headers = _super_admin_headers(platform)
    before = client.get("/api/v1/platform/dashboard", headers=headers).json()

    slug = f"counted-{suffix}"
    created = client.post("/api/v1/platform/tenants", headers=headers, json={
        "display_name": "جهة معدودة", "tenant_slug": slug, "tenant_admin_display_name": "سلمى",
        "tenant_admin_email": "salma@counted.test", "tenant_admin_preferred_language": "ar"})
    _forget_database_at_the_end(platform, slug)
    assert created.status_code == 201, created.text
    pending_slug = f"waiting-{suffix}"
    registered = client.post("/api/v1/tenant-registrations", json={
        "display_name": "جهة منتظرة", "tenant_slug": pending_slug, "tenant_admin_display_name": "رامي",
        "tenant_admin_email": "rami@waiting.test", "password": "waiting-pass-1", "tenant_admin_preferred_language": "ar"})
    _forget_database_at_the_end(platform, pending_slug)
    assert registered.status_code == 201, registered.text

    tenant_headers = {"X-Tenant-Slug": slug}
    customer = client.post("/api/v1/customer-registrations", headers=tenant_headers, json={
        "display_name": "زبون", "email": "customer@counted.test", "password": "customer-pass-1", "preferred_language": "ar"})
    assert customer.status_code == 201, customer.text
    customer_headers = {**tenant_headers, "Authorization": f"Bearer {customer.json()['access_token']}"}
    for title in ("انقطاع الخدمة", "فاتورة مكررة"):
        submitted = client.post("/api/v1/complaints", headers=customer_headers,
                                json={"complaint_title": title, "complaint_description": f"{title} منذ يومين."})
        assert submitted.status_code == 201, submitted.text

    after = client.get("/api/v1/platform/dashboard", headers=headers)

    assert after.status_code == 200, after.text
    body = after.json()
    assert body["registered_tenant_count"] == before["registered_tenant_count"] + 2
    assert body["active_tenant_count"] == before["active_tenant_count"] + 1
    assert body["complaint_count"] == before["complaint_count"] + 2
    row = next(item for item in body["active_tenants"] if item["tenant_slug"] == slug)
    assert (row["display_name"], row["complaint_count"], row["subscription_plan_id"]) == (
        "جهة معدودة", 2, created.json()["subscription_plan_id"])
    assert all(item["tenant_slug"] != pending_slug for item in body["active_tenants"])
    assert body["complaint_count"] == sum(item["complaint_count"] for item in body["active_tenants"])


def test_a_third_organization_from_one_address_in_an_hour_is_refused(platform) -> None:
    client, suffix = platform["client"], platform["suffix"]
    answers = []
    for index in range(3):
        slug = f"limit-{suffix}-{index}"
        answers.append(client.post("/api/v1/tenant-registrations", json={
            "display_name": f"جهة {index}", "tenant_slug": slug, "tenant_admin_display_name": "رامي",
            "tenant_admin_email": f"rami{index}@limit.test", "password": "limit-pass-1", "tenant_admin_preferred_language": "ar"}))
        _forget_database_at_the_end(platform, slug)

    assert [answer.status_code for answer in answers] == [201, 201, 429]
    assert answers[2].json()["error_code"] == "registrations_limit_reached"
    assert answers[2].json()["details"]["registration_kind"] == "tenant"
    assert f"limit-{suffix}-2" not in [entry.tenant_slug for entry in _directory_entries(platform)]  # no database made
