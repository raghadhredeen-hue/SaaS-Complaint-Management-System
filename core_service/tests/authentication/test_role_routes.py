"""The HTTP routes of roles (FR-07): only the tenant admin uses them; refused deletions carry the code the page translates."""

from dataclasses import replace
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import get_role_management, get_role_reader
from core_service.authentication.roles_and_permissions.role_management import RoleManagement
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_role_repository import DEFAULT_ROLE_ID, InMemoryRoleRepository
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryUserAccountRepository,
    user_account,
)

RECORD = "complaint_status_transitions.record"
DOCUMENT = "complaint_resolution.document"
EMPLOYEE_CODES = sorted([
    DOCUMENT, "complaint_due_date.set", "complaint_escalations.raise", "complaint_internal_comments.write", RECORD,
])  # the default role holds every employee code (migrations 0015 and 0018)


@pytest.fixture
def accounts() -> InMemoryUserAccountRepository:
    return InMemoryUserAccountRepository()


@pytest.fixture
def roles(accounts) -> InMemoryRoleRepository:
    return InMemoryRoleRepository(user_account_repository=accounts)


@pytest.fixture
def holder() -> AuthenticatedAccountHolder:
    holder = AuthenticatedAccountHolder()
    holder.account = account_with(AccountType.TENANT_ADMIN)
    return holder


@pytest.fixture
def client(roles, holder) -> TestClient:
    return TestClient(http_test_application(holder, {
        get_role_reader: lambda: roles,
        get_role_management: lambda: RoleManagement(roles),
    }))


def _define(client, **changes):
    return client.post("/api/v1/roles", json={"name_ar": "مغلق الشكاوى", "name_en": "Closer", "permission_codes": [RECORD], **changes})


def test_the_list_shows_the_default_role_first_with_its_permissions_and_employee_count(client, roles, accounts) -> None:
    employee = replace(user_account(uuid4(), AccountType.TENANT_EMPLOYEE), role_id=DEFAULT_ROLE_ID)
    accounts.accounts[employee.user_account_id] = employee
    _define(client)

    listed = client.get("/api/v1/roles").json()

    assert [(item["name_en"], item["permission_codes"], item["is_default"], item["employee_count"]) for item in listed] == [
        ("Employee", EMPLOYEE_CODES, True, 1),
        ("Closer", [RECORD], False, 0),
    ]


def test_the_permissions_a_role_may_hold_are_the_employee_s(client) -> None:
    assert client.get("/api/v1/permission-codes").json() == EMPLOYEE_CODES


def test_defining_answers_201_and_revising_answers_the_revised_role(client) -> None:
    created = _define(client)
    assert created.status_code == 201, created.text

    revised = client.patch(f"/api/v1/roles/{created.json()['role_id']}", json={"permission_codes": [RECORD, DOCUMENT]})

    assert revised.status_code == 200, revised.text
    assert (revised.json()["name_en"], revised.json()["permission_codes"]) == ("Closer", [DOCUMENT, RECORD])


def test_a_role_without_employees_is_deleted(client, roles) -> None:
    created = _define(client).json()

    response = client.delete(f"/api/v1/roles/{created['role_id']}")

    assert response.status_code == 204
    assert [item["name_en"] for item in client.get("/api/v1/roles").json()] == ["Employee"]


@pytest.mark.parametrize(
    ("changes", "status_code", "error_code"),
    [({"name_en": " employee "}, 409, "role_name_taken"),
     ({"permission_codes": ["departments.manage"]}, 422, "role_permission_code_not_assignable"),
     ({"permission_codes": ["complaint_priority_level.assign"]}, 422, "role_permission_code_not_assignable"),
     ({"permission_codes": ["made.up"]}, 422, "request_invalid"),
     ({"name_ar": "  "}, 422, "request_invalid")],
    ids=["name_taken", "admin_only_permission", "delegable_permission", "unknown_code", "name_blank"],
)
def test_definition_refusals_carry_the_code_the_page_translates(client, changes, status_code, error_code) -> None:
    response = _define(client, **changes)

    assert (response.status_code, response.json()["error_code"]) == (status_code, error_code)


def test_deleting_the_default_role_or_a_role_with_employees_is_refused(client, accounts) -> None:
    created = _define(client).json()
    for _ in range(3):
        employee = replace(user_account(uuid4(), AccountType.TENANT_EMPLOYEE), role_id=UUID(created["role_id"]))
        accounts.accounts[employee.user_account_id] = employee

    default = client.delete(f"/api/v1/roles/{DEFAULT_ROLE_ID}")
    in_use = client.delete(f"/api/v1/roles/{created['role_id']}")
    unknown = client.delete(f"/api/v1/roles/{uuid4()}")

    assert (default.status_code, default.json()["error_code"]) == (409, "default_role_cannot_be_deleted")
    assert (in_use.status_code, in_use.json()) == (409, {"error_code": "role_has_employees", "details": {"employee_count": 3}})
    assert (unknown.status_code, unknown.json()["error_code"]) == (404, "role_not_found")


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER], ids=["employee", "customer"])
def test_only_the_tenant_admin_manages_roles(client, holder, roles, account_type) -> None:
    holder.account = account_with(account_type)

    responses = [client.get("/api/v1/roles"), client.get("/api/v1/permission-codes"), _define(client),
                 client.patch(f"/api/v1/roles/{DEFAULT_ROLE_ID}", json={"name_en": "Staff"}),
                 client.delete(f"/api/v1/roles/{DEFAULT_ROLE_ID}")]

    assert [(item.status_code, item.json()["error_code"]) for item in responses] == [(403, "account_lacks_permission")] * 5
    assert list(roles.roles) == [DEFAULT_ROLE_ID]
