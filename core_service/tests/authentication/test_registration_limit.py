"""Step 21 hardening of registrations: 5 customers and 2 organizations from one network address in any hour.

Only accepted registrations count, across every tenant; one more is refused with the moment it is allowed.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.authentication_dependencies import get_customer_registration, get_registration_limit
from core_service.authentication.authentication_domain_errors import RegistrationsLimitReached
from core_service.authentication.registration_limit import (
    REGISTRATION_WINDOW,
    RegistrationKind,
    RegistrationLimit,
    client_address_digest,
    next_registration_allowed_at,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tests.authentication.test_customer_registration import RegistrationBench
from core_service.tests.http_test_application import AuthenticatedAccountHolder, http_test_application
from core_service.tests.in_memory_repositories.in_memory_login_and_registration_records import InMemoryRegistrationRecords

START = datetime(2026, 11, 25, 10, 0, tzinfo=UTC)
TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")


def test_five_customers_and_two_organizations_an_hour() -> None:
    four = [START + timedelta(minutes=minute) for minute in range(4)]
    five = [*four, START + timedelta(minutes=10)]

    assert next_registration_allowed_at(RegistrationKind.CUSTOMER, four, START + timedelta(minutes=20)) is None
    assert next_registration_allowed_at(RegistrationKind.CUSTOMER, five, START + timedelta(minutes=20)) == START + REGISTRATION_WINDOW
    # The next is allowed once the oldest counted registration leaves the hour.
    assert next_registration_allowed_at(RegistrationKind.TENANT, five[:2], START + timedelta(minutes=20)) == START + REGISTRATION_WINDOW
    assert next_registration_allowed_at(RegistrationKind.TENANT, five[:2], START + timedelta(minutes=61)) is None


def test_the_address_is_kept_as_a_digest_and_counted_per_kind() -> None:
    records = InMemoryRegistrationRecords()
    limit = RegistrationLimit(records, lambda: START)
    for _ in range(2):
        limit.record("203.0.113.7", RegistrationKind.TENANT)

    with pytest.raises(RegistrationsLimitReached) as refused:
        limit.ensure_allowed("203.0.113.7", RegistrationKind.TENANT)
    limit.ensure_allowed("203.0.113.7", RegistrationKind.CUSTOMER)  # customers are counted apart
    limit.ensure_allowed("198.51.100.1", RegistrationKind.TENANT)  # another address

    assert refused.value.details == {"registration_kind": "tenant", "next_registration_allowed_at": (START + REGISTRATION_WINDOW).isoformat()}
    assert {digest for digest, _kind, _time in records.records} == {client_address_digest("203.0.113.7")}


def test_over_http_the_sixth_customer_from_one_address_is_refused_and_a_refused_form_costs_nothing() -> None:
    bench = RegistrationBench()
    limit = RegistrationLimit(InMemoryRegistrationRecords(), lambda: START)
    client = TestClient(http_test_application(AuthenticatedAccountHolder(), {
        resolve_request_tenant: lambda: TENANT,
        get_customer_registration: lambda: bench.registration,
        get_registration_limit: lambda: limit,
    }))

    def register(email: str):
        return client.post("/api/v1/customer-registrations", json={
            "display_name": "زبون", "email": email, "password": "customer-pass-1", "preferred_language": "ar",
        })

    taken = register("taken@north.test")  # already used in this tenant: refused, not counted
    accepted = [register(f"customer{index}@north.test").status_code for index in range(5)]
    sixth = register("customer6@north.test")

    assert taken.status_code == 409
    assert accepted == [201] * 5
    assert sixth.status_code == 429 and sixth.json()["error_code"] == "registrations_limit_reached"
    assert sixth.json()["details"]["next_registration_allowed_at"] == (START + REGISTRATION_WINDOW).isoformat()
