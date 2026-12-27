"""Departments over HTTP: only the tenant admin defines and revises them (FR-05); staff read the active ones."""

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.tenant_setup.department_editing import DepartmentEditor
from core_service.tenant_setup.tenant_setup_dependencies import get_department_editor, get_department_reader
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository

BILLING = {"name_ar": "الفوترة", "name_en": "Billing", "description": "فاتورة مبلغ دفع"}


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(AccountType.TENANT_ADMIN)
    return authenticated


@pytest.fixture
def client(authenticated) -> TestClient:
    repository = InMemoryDepartmentRepository()
    return TestClient(http_test_application(authenticated, {
        get_department_reader: lambda: repository,
        get_department_editor: lambda: DepartmentEditor(repository),
    }))


def test_the_tenant_admin_defines_revises_and_deactivates_a_department(client) -> None:
    created = client.post("/api/v1/departments", json=BILLING)
    assert created.status_code == 201
    department_id = created.json()["department_id"]

    revised = client.patch(f"/api/v1/departments/{department_id}", json={"description": "رسوم", "is_active": False})

    assert revised.status_code == 200
    assert (revised.json()["description"], revised.json()["is_active"]) == ("رسوم", False)
    assert client.get("/api/v1/departments").json() == []
    assert [item["name_en"] for item in client.get("/api/v1/departments?include_inactive=true").json()] == ["Billing"]


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER])
def test_nobody_but_the_tenant_admin_can_define_or_revise_departments(client, authenticated, account_type) -> None:
    department_id = client.post("/api/v1/departments", json=BILLING).json()["department_id"]
    authenticated.account = account_with(account_type)

    defined = client.post("/api/v1/departments", json={**BILLING, "name_ar": "أخرى", "name_en": "Other"})
    revised = client.patch(f"/api/v1/departments/{department_id}", json={"is_active": False})

    assert [defined.status_code, revised.status_code] == [403, 403]
    assert defined.json()["error_code"] == "account_lacks_permission"


def test_an_employee_reads_the_active_departments_but_not_the_inactive_ones(client, authenticated) -> None:
    client.post("/api/v1/departments", json=BILLING)
    authenticated.account = account_with(AccountType.TENANT_EMPLOYEE)

    assert [item["name_en"] for item in client.get("/api/v1/departments").json()] == ["Billing"]
    assert client.get("/api/v1/departments?include_inactive=true").status_code == 403


def test_a_customer_cannot_read_the_departments(client, authenticated) -> None:
    authenticated.account = account_with(AccountType.CUSTOMER)

    assert client.get("/api/v1/departments").status_code == 403


def test_a_duplicate_active_name_answers_409_with_the_language(client) -> None:
    client.post("/api/v1/departments", json=BILLING)

    response = client.post("/api/v1/departments", json={**BILLING, "name_ar": "أخرى"})

    assert response.status_code == 409
    assert response.json() == {"error_code": "department_name_taken", "details": {"language": "en"}}


def test_names_are_required_and_limited(client) -> None:
    assert client.post("/api/v1/departments", json={**BILLING, "name_en": "  "}).status_code == 422
    assert client.post("/api/v1/departments", json={**BILLING, "name_en": "x" * 81}).status_code == 422
