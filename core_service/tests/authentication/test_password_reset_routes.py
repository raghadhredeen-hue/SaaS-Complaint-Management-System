"""Password recovery over HTTP (FR-27): no login needed, the same answers for any email, 204 once the password is set."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.authentication_dependencies import get_password_reset
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tests.authentication.test_password_reset import TENANT_ID, PasswordResetBench, _account
from core_service.tests.http_test_application import AuthenticatedAccountHolder, http_test_application

TENANT = ResolvedTenant(TENANT_ID, "north-telecom", "tenant_north_telecom", "North Telecom")


@pytest.fixture
def bench() -> PasswordResetBench:
    return PasswordResetBench(_account())


@pytest.fixture
def client(bench) -> TestClient:
    return TestClient(http_test_application(AuthenticatedAccountHolder(), {
        resolve_request_tenant: lambda: TENANT,
        get_password_reset: lambda: bench.password_reset,
    }))


def test_a_known_and_an_unknown_email_get_the_same_answers(client, bench) -> None:
    known = client.post("/api/v1/auth/password-reset-requests", json={"email": "customer@north.test"})
    unknown = client.post("/api/v1/auth/password-reset-requests", json={"email": "nobody@north.test"})
    known_again = client.post("/api/v1/auth/password-reset-requests", json={"email": "customer@north.test"})
    unknown_again = client.post("/api/v1/auth/password-reset-requests", json={"email": "nobody@north.test"})

    assert (known.status_code, known.json()) == (unknown.status_code, unknown.json())
    assert known.status_code == 202 and known.json()["links_left"] == 1
    assert (known_again.status_code, known_again.json()) == (unknown_again.status_code, unknown_again.json())
    assert known_again.status_code == 429
    assert known_again.json()["error_code"] == "password_reset_requests_limit_reached"
    assert set(known_again.json()["details"]) == {"next_request_allowed_at", "links_left"}
    assert len(bench.requested) == 1


def test_the_link_sets_the_password_then_is_refused(client, bench) -> None:
    client.post("/api/v1/auth/password-reset-requests", json={"email": "customer@north.test"})
    body = {"password_reset_token": bench.token_from_the_email(), "new_password": "new-password-1"}

    first = client.post("/api/v1/auth/password-resets", json=body)
    second = client.post("/api/v1/auth/password-resets", json=body)

    assert first.status_code == 204, first.text
    assert second.status_code == 400
    assert second.json()["error_code"] == "password_reset_link_invalid"


def test_a_new_password_shorter_than_8_characters_is_refused(client, bench) -> None:
    client.post("/api/v1/auth/password-reset-requests", json={"email": "customer@north.test"})

    response = client.post(
        "/api/v1/auth/password-resets", json={"password_reset_token": bench.token_from_the_email(), "new_password": "short"}
    )

    assert response.status_code == 422
    assert response.json()["error_code"] == "request_invalid"


def test_a_tampered_token_is_refused(client) -> None:
    response = client.post("/api/v1/auth/password-resets", json={"password_reset_token": "x.y.z", "new_password": "new-password-1"})

    assert response.status_code == 400
    assert response.json()["error_code"] == "password_reset_link_invalid"
