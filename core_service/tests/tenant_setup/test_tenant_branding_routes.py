"""The organization's look over HTTP (FR-04): only the tenant admin changes it; anyone reads it and fetches its logo."""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tenant_setup.tenant_branding_management import TenantBrandingManagement, TenantLogoReading
from core_service.tenant_setup.tenant_profile import TenantProfile
from core_service.tenant_setup.tenant_setup_dependencies import (
    get_tenant_branding_management,
    get_tenant_branding_reader,
    get_tenant_logo_reading,
    get_tenant_profile_reader,
)
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_complaint_attachment_repository import InMemoryTenantFileStorage
from core_service.tests.in_memory_repositories.in_memory_tenant_branding_repository import InMemoryTenantBrandingRepository
from core_service.tests.in_memory_repositories.in_memory_tenant_profile_repository import InMemoryTenantProfileRepository

TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
LOGO_ID = UUID(int=7)


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    holder = AuthenticatedAccountHolder()
    holder.account = account_with(AccountType.TENANT_ADMIN)
    return holder


@pytest.fixture
def repository() -> InMemoryTenantBrandingRepository:
    return InMemoryTenantBrandingRepository()


@pytest.fixture
def client(authenticated, repository) -> TestClient:
    storage = InMemoryTenantFileStorage()
    management = TenantBrandingManagement(
        repository, storage, DomainEventDispatcher(DomainEventSubscriptions()), new_logo_id=lambda: LOGO_ID
    )
    return TestClient(http_test_application(authenticated, {
        resolve_request_tenant: lambda: TENANT,
        get_tenant_branding_management: lambda: management,
        get_tenant_branding_reader: lambda: repository,
        get_tenant_logo_reading: lambda: TenantLogoReading(repository, storage),
        get_tenant_profile_reader: lambda: InMemoryTenantProfileRepository(TenantProfile()),
    }))


def test_the_tenant_admin_sets_the_colour_and_the_login_page_reads_it(client) -> None:
    response = client.put("/api/v1/tenant/branding", json={"brand_color": "#1e3a8a"})

    assert response.status_code == 200, response.text
    assert response.json() == {"brand_color": "#1E3A8A", "logo_url": None}
    assert client.get("/api/v1/public/tenant-branding").json()["brand_color"] == "#1E3A8A"


@pytest.mark.parametrize(
    ("color", "error_code"),
    [("#FFD700", "tenant_brand_color_too_light"), ("gold", "request_invalid")],
)
def test_a_colour_too_light_or_malformed_is_refused(client, color, error_code) -> None:
    response = client.put("/api/v1/tenant/branding", json={"brand_color": color})

    assert response.status_code == 422
    assert response.json()["error_code"] == error_code


def test_an_uploaded_logo_gets_a_public_address_that_serves_it(client) -> None:
    uploaded = client.post("/api/v1/tenant/branding/logo", files={"file": ("logo.png", PNG, "image/png")})

    logo_url = f"/api/v1/public/tenants/north-telecom/logos/{LOGO_ID}"
    assert uploaded.status_code == 200, uploaded.text
    assert uploaded.json() == {"brand_color": None, "logo_url": logo_url}
    assert client.get("/api/v1/public/tenant-branding").json()["logo_url"] == logo_url
    served = client.get(logo_url)
    assert served.status_code == 200 and served.content == PNG
    assert served.headers["content-type"] == "image/png"
    assert served.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert client.get(f"/api/v1/public/tenants/north-telecom/logos/{uuid4()}").status_code == 404


def test_a_removed_logo_is_no_longer_served(client) -> None:
    client.post("/api/v1/tenant/branding/logo", files={"file": ("logo.png", PNG, "image/png")})

    removed = client.delete("/api/v1/tenant/branding/logo")

    assert removed.json() == {"brand_color": None, "logo_url": None}
    response = client.get(f"/api/v1/public/tenants/north-telecom/logos/{LOGO_ID}")
    assert response.status_code == 404 and response.json()["error_code"] == "tenant_logo_not_found"


@pytest.mark.parametrize(
    ("content", "status", "error_code"),
    [(b"GIF89a" + b"\x00" * 10, 415, "tenant_logo_type_not_allowed"), (PNG * 40_000, 413, "tenant_logo_too_large")],
)
def test_a_logo_of_another_type_or_too_large_is_refused(client, content, status, error_code) -> None:
    response = client.post("/api/v1/tenant/branding/logo", files={"file": ("logo.png", content, "image/png")})

    assert response.status_code == status
    assert response.json()["error_code"] == error_code


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER])
def test_only_the_tenant_admin_changes_the_look(client, authenticated, account_type) -> None:
    authenticated.account = account_with(account_type)

    assert client.put("/api/v1/tenant/branding", json={"brand_color": "#1E3A8A"}).status_code == 403
    assert client.post("/api/v1/tenant/branding/logo", files={"file": ("logo.png", PNG, "image/png")}).status_code == 403
    assert client.delete("/api/v1/tenant/branding/logo").status_code == 403
