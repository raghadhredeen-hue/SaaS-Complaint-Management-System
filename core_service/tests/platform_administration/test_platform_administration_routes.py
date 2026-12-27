"""The HTTP routes of platform administration (FR-01): the setup page, the super admin's tenants, and the public
registration. Only a super admin reaches `/platform/tenants`; refusals carry the code the pages translate."""

import base64
from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.authentication_domain_errors import AuthenticationRequired
from core_service.authentication.login_attempt_limit import NoLoginAttemptLimit
from core_service.authentication.super_admin_account import SuperAdminAccount
from core_service.authentication.super_admin_login import SuperAdminLogin
from core_service.platform_administration.platform_administration_dependencies import (
    get_authenticated_super_admin,
    get_platform_setup,
    get_super_admin_login,
    get_tenant_account_management,
)
from core_service.platform_administration.platform_setup import PlatformSetup
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus
from core_service.tests.http_test_application import AuthenticatedAccountHolder, http_test_application
from core_service.tests.in_memory_repositories.in_memory_platform_repositories import (
    InMemoryPlatformAuditLog,
    InMemorySuperAdminAccountRepository,
    entry,
)
from core_service.tests.platform_administration.test_tenant_account_management import Bench

ISSUANCE = AccessTokenIssuance("test-signing-key-with-at-least-32-characters", timedelta(hours=1))
OWNER = SuperAdminAccount(uuid4(), "owner@platform.test", "المالك")


class SuperAdminHolder:
    def __init__(self) -> None:
        self.account: SuperAdminAccount | None = OWNER

    def __call__(self) -> SuperAdminAccount:
        if self.account is None:
            raise AuthenticationRequired()
        return self.account


@pytest.fixture
def bench() -> Bench:
    return Bench([entry("north-telecom", TenantAccessStatus.ACTIVE, "North Telecom")])


@pytest.fixture
def super_admin() -> SuperAdminHolder:
    return SuperAdminHolder()


@pytest.fixture
def super_admins() -> InMemorySuperAdminAccountRepository:
    return InMemorySuperAdminAccountRepository()


@pytest.fixture
def client(bench, super_admin, super_admins) -> TestClient:
    return TestClient(http_test_application(AuthenticatedAccountHolder(), {
        get_platform_setup: lambda: PlatformSetup(super_admins, super_admins, ISSUANCE, InMemoryPlatformAuditLog()),
        get_super_admin_login: lambda: SuperAdminLogin(super_admins, ISSUANCE, NoLoginAttemptLimit()),
        get_tenant_account_management: lambda: bench.management,
        get_authenticated_super_admin: super_admin,
    }))


def _registration(**changes) -> dict:
    return {"display_name": "مستشفى الأمل", "tenant_slug": "Al-Amal-Hospital", "tenant_admin_display_name": "سارة",
            "tenant_admin_email": "sara@al-amal.example", "password": "amal-pass-1", "tenant_admin_preferred_language": "ar",
            **changes}


def test_the_setup_page_works_once_and_logs_the_owner_in(client) -> None:
    assert client.get("/api/v1/platform/setup").json() == {"is_open": True}

    created = client.post("/api/v1/platform/setup", json={"display_name": "المالك", "email": "owner@platform.test",
                                                           "password": "platform-pass-1"})
    again = client.post("/api/v1/platform/setup", json={"display_name": "دخيل", "email": "x@platform.test",
                                                         "password": "intruder-pass-1"})
    login = client.post("/api/v1/platform/auth/login", json={"email": "owner@platform.test", "password": "platform-pass-1"})

    assert created.status_code == 201 and created.json()["display_name"] == "المالك"
    assert ISSUANCE.verify_platform_access_token(created.json()["access_token"])
    assert (again.status_code, again.json()["error_code"]) == (409, "platform_already_set_up")
    assert client.get("/api/v1/platform/setup").json() == {"is_open": False}
    assert login.status_code == 200 and login.json()["email"] == "owner@platform.test"


def test_a_short_setup_password_is_refused(client) -> None:
    response = client.post("/api/v1/platform/setup", json={"display_name": "المالك", "email": "owner@platform.test",
                                                            "password": "short"})

    assert (response.status_code, response.json()["error_code"]) == (422, "request_invalid")


def test_a_registration_answers_201_waiting_for_approval(client, bench) -> None:
    response = client.post("/api/v1/tenant-registrations", json=_registration())

    assert response.status_code == 201, response.text
    assert response.json() == {"tenant_slug": "al-amal-hospital", "display_name": "مستشفى الأمل",
                               "access_status": "pending_approval"}


@pytest.mark.parametrize(
    ("changes", "status_code", "error_code"),
    [({"tenant_slug": "north-telecom"}, 409, "tenant_slug_taken"),
     ({"tenant_slug": "9 bad"}, 422, "tenant_slug_invalid"),
     ({"tenant_admin_email": "sara-at-al-amal"}, 422, "email_address_invalid"),
     ({"password": "short"}, 422, "request_invalid"),
     ({"display_name": "  "}, 422, "request_invalid"),
     ({"initial_logo_file_name": "logo.png", "initial_logo_content_base64": "@@not base64@@"}, 422, "request_invalid")],
    ids=["slug_taken", "slug_invalid", "email_invalid", "password_short", "name_blank", "logo_not_base64"],
)
def test_registration_refusals_carry_the_code_the_page_translates(client, changes, status_code, error_code) -> None:
    response = client.post("/api/v1/tenant-registrations", json=_registration(**changes))

    assert (response.status_code, response.json()["error_code"]) == (status_code, error_code)


def test_a_logo_that_is_not_base64_is_422_and_nothing_is_created(client, bench) -> None:
    response = client.post("/api/v1/platform/tenants", json={
        "display_name": "جامعة الشمال", "tenant_slug": "north-university", "tenant_admin_display_name": "خالد",
        "tenant_admin_email": "khaled@north-university.example", "tenant_admin_preferred_language": "en",
        "initial_logo_file_name": "logo.png", "initial_logo_content_base64": "@@not base64@@",
    })

    assert (response.status_code, response.json()["error_code"]) == (422, "request_invalid")
    assert bench.tenants.provisioned == []


def test_a_base64_logo_reaches_provisioning_decoded(client, bench) -> None:
    png = b"\x89PNG\r\n\x1a\nlogo"

    response = client.post("/api/v1/tenant-registrations", json=_registration(
        initial_logo_file_name="logo.png", initial_logo_content_base64=base64.b64encode(png).decode()))

    assert response.status_code == 201, response.text
    logo = bench.tenants.provisioned[-1]["initial_logo"]
    assert (logo.content, logo.file_name) == (png, "logo.png")


def test_the_super_admin_lists_creates_approves_and_suspends(client, bench) -> None:
    client.post("/api/v1/tenant-registrations", json=_registration())
    created = client.post("/api/v1/platform/tenants", json={
        "display_name": "جامعة الشمال", "tenant_slug": "north-university", "tenant_admin_display_name": "خالد",
        "tenant_admin_email": "khaled@north-university.example", "tenant_admin_preferred_language": "en",
    })
    listed = client.get("/api/v1/platform/tenants").json()

    assert created.status_code == 201 and created.json()["access_status"] == "active"
    assert [(item["tenant_slug"], item["access_status"], item["registration_source"]) for item in listed] == [
        ("al-amal-hospital", "pending_approval", "self_registration"),
        ("north-telecom", "active", "super_admin"),
        ("north-university", "active", "super_admin"),
    ]
    pending_id = listed[0]["tenant_id"]
    approved = client.patch(f"/api/v1/platform/tenants/{pending_id}", json={"access_status": "active"})
    suspended = client.patch(f"/api/v1/platform/tenants/{pending_id}", json={"access_status": "suspended", "display_name": "الأمل"})
    assert approved.json()["access_status"] == "active"
    assert (suspended.json()["access_status"], suspended.json()["display_name"]) == ("suspended", "الأمل")


@pytest.mark.parametrize(
    ("body", "status_code", "error_code"),
    [({"access_status": "pending_approval"}, 409, "tenant_access_status_change_not_allowed"),
     ({"tenant_slug": "other"}, 422, "request_invalid"),
     ({"display_name": ""}, 422, "request_invalid")],
    ids=["back_to_pending", "address_cannot_change", "name_blank"],
)
def test_revision_refusals_carry_the_code_the_page_translates(client, bench, body, status_code, error_code) -> None:
    [north] = bench.directory.entries.values()

    response = client.patch(f"/api/v1/platform/tenants/{north.tenant_id}", json=body)

    assert (response.status_code, response.json()["error_code"]) == (status_code, error_code)


def test_an_unknown_tenant_is_404(client) -> None:
    response = client.patch(f"/api/v1/platform/tenants/{uuid4()}", json={"display_name": "x"})

    assert (response.status_code, response.json()["error_code"]) == (404, "tenant_account_not_found")


def test_without_a_super_admin_the_tenants_routes_answer_401(client, super_admin, bench) -> None:
    super_admin.account = None

    responses = [client.get("/api/v1/platform/tenants"),
                 client.post("/api/v1/platform/tenants", json={}),
                 client.patch(f"/api/v1/platform/tenants/{uuid4()}", json={"access_status": "suspended"})]

    assert [(item.status_code, item.json()["error_code"]) for item in responses] == [(401, "authentication_required")] * 3
    assert bench.tenants.provisioned == []


@pytest.fixture
def plan_client(super_admin):
    from core_service.platform_administration.platform_administration_dependencies import get_subscription_plan_management
    from core_service.platform_administration.subscription_plan_management import SubscriptionPlanManagement
    from core_service.tests.in_memory_repositories.in_memory_platform_repositories import InMemorySubscriptionPlans

    plans = InMemorySubscriptionPlans()
    management = SubscriptionPlanManagement(plans, InMemoryPlatformAuditLog())
    client = TestClient(http_test_application(AuthenticatedAccountHolder(), {
        get_subscription_plan_management: lambda: management, get_authenticated_super_admin: super_admin,
    }))
    return client, plans


def test_the_super_admin_defines_lists_and_revises_plans(plan_client) -> None:
    client, _plans = plan_client
    created = client.post("/api/v1/platform/subscription-plans", json={
        "name_ar": "المؤسسات", "name_en": "Enterprise", "max_active_employee_accounts": None, "max_complaints_per_month": None})
    assert created.status_code == 201, created.text
    plan_id = created.json()["subscription_plan_id"]
    revised = client.patch(f"/api/v1/platform/subscription-plans/{plan_id}", json={"max_complaints_per_month": 900})
    made_default = client.patch(f"/api/v1/platform/subscription-plans/{plan_id}", json={"is_default": True})
    listed = client.get("/api/v1/platform/subscription-plans").json()
    assert revised.json()["max_complaints_per_month"] == 900 and revised.json()["max_active_employee_accounts"] is None
    assert made_default.json()["is_default"] is True
    assert [(plan["name_en"], plan["is_default"], plan["tenant_count"]) for plan in listed] == [
        ("Enterprise", True, 0), ("Basic", False, 0)]


def test_deleting_a_plan_with_tenants_is_409_with_their_count(plan_client) -> None:
    client, plans = plan_client
    created = client.post("/api/v1/platform/subscription-plans", json={
        "name_ar": "المتقدمة", "name_en": "Advanced", "max_active_employee_accounts": 50, "max_complaints_per_month": 3000})
    plan_id = created.json()["subscription_plan_id"]
    from uuid import UUID as _UUID
    plans.tenant_counts[_UUID(plan_id)] = 1
    refused = client.delete(f"/api/v1/platform/subscription-plans/{plan_id}")
    assert refused.status_code == 409
    assert refused.json()["error_code"] == "subscription_plan_in_use" and refused.json()["details"] == {"tenant_count": 1}
    plans.tenant_counts.clear()
    assert client.delete(f"/api/v1/platform/subscription-plans/{plan_id}").status_code == 204


def test_is_default_false_and_out_of_range_limits_are_refused(plan_client) -> None:
    client, plans = plan_client
    basic_id = str(plans.default_plan().subscription_plan_id)
    assert client.patch(f"/api/v1/platform/subscription-plans/{basic_id}", json={"is_default": False}).status_code == 422
    assert client.patch(f"/api/v1/platform/subscription-plans/{basic_id}",
                        json={"max_active_employee_accounts": 0}).status_code == 422


def test_only_a_super_admin_reaches_the_plans(plan_client, super_admin) -> None:
    client, _plans = plan_client
    super_admin.account = None
    assert client.get("/api/v1/platform/subscription-plans").status_code == 401


@pytest.fixture
def dashboard_client(super_admin):
    from core_service.platform_administration.platform_administration_dependencies import get_platform_dashboard_query
    from core_service.repositories.platform_administration.platform_dashboard_query import PlatformDashboardQuery
    from core_service.tests.in_memory_repositories.in_memory_platform_repositories import InMemoryTenantDirectory

    tenants = [entry("north-telecom", TenantAccessStatus.ACTIVE, "North Telecom"),
               entry("south-bank", TenantAccessStatus.ACTIVE, "South Bank"),
               entry("new-clinic", TenantAccessStatus.PENDING_APPROVAL, "عيادة جديدة")]
    counts = {"north-telecom": 9, "south-bank": 0, "new-clinic": 4}
    query = PlatformDashboardQuery(InMemoryTenantDirectory(tenants), lambda tenant: counts[tenant.tenant_slug])
    return TestClient(http_test_application(AuthenticatedAccountHolder(), {
        get_platform_dashboard_query: lambda: query, get_authenticated_super_admin: super_admin,
    }))


def test_the_dashboard_counts_the_active_tenants_and_their_complaints(dashboard_client) -> None:
    response = dashboard_client.get("/api/v1/platform/dashboard")

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["registered_tenant_count"], body["active_tenant_count"], body["complaint_count"]) == (3, 2, 9)
    assert [(row["tenant_slug"], row["display_name"], row["complaint_count"]) for row in body["active_tenants"]] == [
        ("north-telecom", "North Telecom", 9), ("south-bank", "South Bank", 0)]
    assert set(body["active_tenants"][0]) == {"tenant_id", "tenant_slug", "display_name", "subscription_plan_id", "complaint_count"}


def test_only_a_super_admin_reaches_the_dashboard(dashboard_client, super_admin) -> None:
    super_admin.account = None

    response = dashboard_client.get("/api/v1/platform/dashboard")

    assert (response.status_code, response.json()["error_code"]) == (401, "authentication_required")
