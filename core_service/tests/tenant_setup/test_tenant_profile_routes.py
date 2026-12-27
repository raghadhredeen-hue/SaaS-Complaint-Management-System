"""The organization's profile over HTTP (FR-08): only the tenant admin fills in the form; every account of the tenant reads it."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_setup.tenant_profile import TenantProfile
from core_service.tenant_setup.tenant_profile_editing import TenantProfileEditor
from core_service.tenant_setup.tenant_setup_dependencies import get_tenant_profile_editor, get_tenant_profile_reader
from core_service.tenant_setup.tenant_setup_domain_events import TenantProfileRevised
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_tenant_profile_repository import InMemoryTenantProfileRepository

TENANT_ADMIN_ID = uuid4()
FORM = {
    "organization_name_ar": "  شركة الشمال للاتصالات ",
    "organization_name_en": "North Telecom",
    "contact_email": "care@north.example",
    "contact_phone_number": "+963 11 222 3333",
    "postal_address": "",
    "working_hours": "الأحد إلى الخميس، 8:00 إلى 16:00",
}


@pytest.fixture
def profiles() -> InMemoryTenantProfileRepository:
    return InMemoryTenantProfileRepository(TenantProfile(organization_name_ar="North Telecom", organization_name_en="North Telecom"))


@pytest.fixture
def fired_events() -> list[object]:
    return []


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(AccountType.TENANT_ADMIN, account_id=TENANT_ADMIN_ID)
    return authenticated


@pytest.fixture
def client(authenticated, profiles, fired_events) -> TestClient:
    subscriptions = DomainEventSubscriptions()
    subscriptions.subscribe_in_transaction(TenantProfileRevised, fired_events.append)
    editor = TenantProfileEditor(profiles, DomainEventDispatcher(subscriptions))
    return TestClient(http_test_application(authenticated, {
        get_tenant_profile_reader: lambda: profiles,
        get_tenant_profile_editor: lambda: editor,
    }))


def test_the_tenant_admin_fills_in_the_form_and_fires_the_event(client, profiles, fired_events) -> None:
    response = client.put("/api/v1/tenant/profile", json=FORM)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["organization_name_ar"] == "شركة الشمال للاتصالات"  # trimmed
    assert body["postal_address"] is None  # an empty optional field is stored as no value
    assert body["revised_at"] is not None
    assert profiles.stored.revised_by_account_id == TENANT_ADMIN_ID
    [event] = fired_events
    assert event.revised_by_account_id == TENANT_ADMIN_ID


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER])
def test_nobody_but_the_tenant_admin_fills_in_the_form(client, authenticated, profiles, fired_events, account_type) -> None:
    authenticated.account = account_with(account_type)

    response = client.put("/api/v1/tenant/profile", json=FORM)

    assert response.status_code == 403
    assert (profiles.save_count, fired_events) == (0, [])


@pytest.mark.parametrize("account_type", [AccountType.TENANT_ADMIN, AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER])
def test_every_account_of_the_tenant_reads_the_profile(client, authenticated, account_type) -> None:
    authenticated.account = account_with(account_type)

    response = client.get("/api/v1/tenant/profile")

    assert response.status_code == 200
    assert response.json()["organization_name_en"] == "North Telecom"


@pytest.mark.parametrize(
    "invalid",
    [
        {"organization_name_ar": " "},
        {"organization_name_en": "x" * 121},
        {"contact_email": "not-an-email"},
        {"contact_phone_number": "call me"},
        {"working_hours": "x" * 201},
        {"unknown_field": "x"},
    ],
    ids=["blank_arabic_name", "long_english_name", "email_shape", "phone_shape", "long_working_hours", "unknown_field"],
)
def test_an_invalid_form_is_refused_and_fires_nothing(client, profiles, fired_events, invalid) -> None:
    response = client.put("/api/v1/tenant/profile", json={**FORM, **invalid})

    assert response.status_code == 422
    assert (profiles.save_count, fired_events) == (0, [])


def test_an_unknown_time_zone_is_422_with_its_code(client) -> None:
    refused = client.put("/api/v1/tenant/profile", json={**FORM, "time_zone": "Not/AZone"})
    assert refused.status_code == 422
    assert refused.json()["error_code"] == "tenant_time_zone_unknown"


def test_the_form_without_a_time_zone_keeps_the_current_one(client, profiles) -> None:
    saved = client.put("/api/v1/tenant/profile", json={**FORM, "time_zone": "Europe/Berlin"})
    again = client.put("/api/v1/tenant/profile", json=FORM)
    assert saved.json()["time_zone"] == "Europe/Berlin" and again.json()["time_zone"] == "Europe/Berlin"
