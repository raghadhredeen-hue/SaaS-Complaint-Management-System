"""What a tenant's address shows before login: its names, always one per language, and its look once set (FR-04)."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.authentication_domain_errors import AuthenticationRequired
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tenant_resolver.tenant_resolver_domain_errors import TenantNotFound
from core_service.tenant_setup.public_tenant_branding import PublicTenantBranding, public_tenant_branding_of
from core_service.tenant_setup.tenant_profile import TenantProfile
from core_service.tenant_setup.tenant_setup_dependencies import get_tenant_branding_reader, get_tenant_profile_reader
from core_service.tests.http_test_application import http_test_application
from core_service.tests.in_memory_repositories.in_memory_tenant_branding_repository import InMemoryTenantBrandingRepository
from core_service.tests.in_memory_repositories.in_memory_tenant_profile_repository import InMemoryTenantProfileRepository

TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom (registered)")


@pytest.mark.parametrize(
    ("profile", "expected_names"),
    [
        (TenantProfile(organization_name_ar="شركة الشمال للاتصالات", organization_name_en="North Telecom"),
         ("شركة الشمال للاتصالات", "North Telecom")),
        (TenantProfile(organization_name_ar="شركة الشمال للاتصالات"), ("شركة الشمال للاتصالات", "شركة الشمال للاتصالات")),
        (TenantProfile(organization_name_en="North Telecom"), ("North Telecom", "North Telecom")),
        (TenantProfile(), ("North Telecom (registered)", "North Telecom (registered)")),
    ],
    ids=["both_names", "arabic_only", "english_only", "empty_profile_uses_the_registered_name"],
)
def test_each_language_has_a_name(profile, expected_names) -> None:
    branding = public_tenant_branding_of(profile, "North Telecom (registered)")

    assert (branding.organization_name_ar, branding.organization_name_en) == expected_names
    assert branding.logo_url is None


class NobodyIsLoggedIn:
    def __call__(self):
        raise AuthenticationRequired()


def _client(resolve) -> TestClient:
    profiles = InMemoryTenantProfileRepository(
        TenantProfile(organization_name_ar="شركة الشمال للاتصالات", organization_name_en="North Telecom")
    )
    return TestClient(http_test_application(NobodyIsLoggedIn(), {  # type: ignore[arg-type]
        resolve_request_tenant: resolve,
        get_tenant_profile_reader: lambda: profiles,
        get_tenant_branding_reader: lambda: InMemoryTenantBrandingRepository(),
    }))


def test_the_login_page_reads_it_without_logging_in() -> None:
    response = _client(lambda: TENANT).get("/api/v1/public/tenant-branding")

    assert response.status_code == 200, response.text
    assert response.json() == {
        "organization_name_ar": "شركة الشمال للاتصالات",
        "organization_name_en": "North Telecom",
        "logo_url": None,
        "time_zone": "Asia/Damascus",
        "brand_color": None,
    }


def test_an_address_of_no_registered_tenant_answers_tenant_not_found() -> None:
    def no_such_tenant():
        raise TenantNotFound()

    response = _client(no_such_tenant).get("/api/v1/public/tenant-branding")

    assert response.status_code == 404
    assert response.json()["error_code"] == "tenant_not_found"


def test_the_record_holds_only_what_a_visitor_may_see() -> None:
    assert set(PublicTenantBranding.__dataclass_fields__) == {
        "organization_name_ar", "organization_name_en", "logo_url", "time_zone", "brand_color",
    }
