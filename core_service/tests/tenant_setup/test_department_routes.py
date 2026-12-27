"""Departments over HTTP: staff read the active ones (FR-05).

Sprint 1 (account management): reading only, for choosing an employee's department (FR-06). Defining and revising
a department over HTTP, and their tests, return with the departments page (FR-05, Sprint 2); the test department
is added through `DepartmentEditor`, the same editor the demo seeding uses.
"""

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.tenant_setup.department_editing import DepartmentEditor
from core_service.tenant_setup.tenant_setup_dependencies import get_department_reader
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository

BILLING = {"name_ar": "الفوترة", "name_en": "Billing", "description": "فاتورة مبلغ دفع"}


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(AccountType.TENANT_ADMIN)
    return authenticated


@pytest.fixture
def repository() -> InMemoryDepartmentRepository:
    return InMemoryDepartmentRepository()


@pytest.fixture
def client(authenticated, repository) -> TestClient:
    return TestClient(http_test_application(authenticated, {
        get_department_reader: lambda: repository,
    }))


def test_an_employee_reads_the_active_departments_but_not_the_inactive_ones(client, authenticated, repository) -> None:
    DepartmentEditor(repository).define_department(**BILLING)
    authenticated.account = account_with(AccountType.TENANT_EMPLOYEE)

    assert [item["name_en"] for item in client.get("/api/v1/departments").json()] == ["Billing"]
    assert client.get("/api/v1/departments?include_inactive=true").status_code == 403


def test_a_customer_cannot_read_the_departments(client, authenticated) -> None:
    authenticated.account = account_with(AccountType.CUSTOMER)

    assert client.get("/api/v1/departments").status_code == 403
