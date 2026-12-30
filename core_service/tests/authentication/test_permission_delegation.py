"""Delegating the priority permission (point 5): the tenant admin grants it to chosen employees, and can revoke it."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import (
    get_employee_account_reader,
    get_permission_delegation_editor,
    get_permission_delegation_reader,
)
from core_service.authentication.authentication_domain_errors import (
    AccountIsNotAnActiveTenantEmployee,
    PermissionCodeNotDelegable,
    PermissionDelegationAlreadyGranted,
    PermissionDelegationNotFound,
)
from core_service.authentication.permission_catalog import TENANT_ADMIN_ONLY_PERMISSION_CODES, PermissionCode
from core_service.authentication.permission_delegations.permission_delegation_editing import (
    PermissionDelegationEditor,
)
from core_service.authentication.user_accounts.active_tenant_employee_check import ActiveTenantEmployeeCheck
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryPermissionDelegationRepository,
    InMemoryUserAccountRepository,
    user_account,
)

ADMIN_ID, EMPLOYEE_ID, CUSTOMER_ID = uuid4(), uuid4(), uuid4()
PRIORITY = PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN


@pytest.fixture
def accounts() -> InMemoryUserAccountRepository:
    return InMemoryUserAccountRepository([
        user_account(ADMIN_ID, AccountType.TENANT_ADMIN, "المدير"),
        user_account(EMPLOYEE_ID, AccountType.TENANT_EMPLOYEE, "موظف الفوترة"),
        user_account(CUSTOMER_ID, AccountType.CUSTOMER, "زبون"),
    ])


@pytest.fixture
def delegations() -> InMemoryPermissionDelegationRepository:
    return InMemoryPermissionDelegationRepository()


@pytest.fixture
def editor(accounts, delegations) -> PermissionDelegationEditor:
    return PermissionDelegationEditor(delegations, delegations, ActiveTenantEmployeeCheck(accounts), lambda: datetime.now(UTC))


def test_a_granted_delegation_adds_the_code_to_the_employee(editor, delegations) -> None:
    delegation = editor.grant_delegated_permission(EMPLOYEE_ID, PRIORITY, ADMIN_ID)

    assert delegations.delegated_permission_codes_of(EMPLOYEE_ID) == {PRIORITY}
    assert (delegation.granted_by_account_id, delegation.permission_code) == (ADMIN_ID, PRIORITY)


@pytest.mark.parametrize("permission_code", sorted(TENANT_ADMIN_ONLY_PERMISSION_CODES | {PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD}))
def test_only_a_delegable_code_can_be_delegated(editor, permission_code) -> None:
    with pytest.raises(PermissionCodeNotDelegable):
        editor.grant_delegated_permission(EMPLOYEE_ID, permission_code, ADMIN_ID)


@pytest.mark.parametrize("account_id", [ADMIN_ID, CUSTOMER_ID, uuid4()], ids=["tenant_admin", "customer", "unknown"])
def test_only_an_active_employee_can_be_a_delegate(editor, account_id) -> None:
    with pytest.raises(AccountIsNotAnActiveTenantEmployee):
        editor.grant_delegated_permission(account_id, PRIORITY, ADMIN_ID)


def test_the_same_delegation_cannot_be_granted_twice(editor) -> None:
    editor.grant_delegated_permission(EMPLOYEE_ID, PRIORITY, ADMIN_ID)

    with pytest.raises(PermissionDelegationAlreadyGranted):
        editor.grant_delegated_permission(EMPLOYEE_ID, PRIORITY, ADMIN_ID)


def test_revoking_removes_the_code(editor, delegations) -> None:
    delegation = editor.grant_delegated_permission(EMPLOYEE_ID, PRIORITY, ADMIN_ID)

    editor.revoke_delegated_permission(delegation.permission_delegation_id)

    assert delegations.delegated_permission_codes_of(EMPLOYEE_ID) == frozenset()
    with pytest.raises(PermissionDelegationNotFound):
        editor.revoke_delegated_permission(delegation.permission_delegation_id)


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(AccountType.TENANT_ADMIN, account_id=ADMIN_ID)
    return authenticated


@pytest.fixture
def client(authenticated, editor, delegations, accounts) -> TestClient:
    return TestClient(http_test_application(authenticated, {
        get_permission_delegation_editor: lambda: editor,
        get_permission_delegation_reader: lambda: delegations,
        get_employee_account_reader: lambda: accounts,
    }))


def test_the_tenant_admin_lists_employees_grants_lists_and_revokes_over_http(client) -> None:
    [employee] = client.get("/api/v1/employees").json()
    granted = client.post("/api/v1/permission-delegations", json={"delegate_account_id": employee["account_id"], "permission_code": PRIORITY.value})
    listed = client.get("/api/v1/permission-delegations").json()
    revoked = client.delete(f"/api/v1/permission-delegations/{granted.json()['permission_delegation_id']}")

    assert employee["display_name"] == "موظف الفوترة"
    assert granted.status_code == 201
    assert [(item["delegate_account_id"], item["granted_by_account_id"]) for item in listed] == [(str(EMPLOYEE_ID), str(ADMIN_ID))]
    assert revoked.status_code == 204
    assert client.get("/api/v1/permission-delegations").json() == []


def test_refusals_answer_with_their_codes(client) -> None:
    not_delegable = client.post("/api/v1/permission-delegations", json={"delegate_account_id": str(EMPLOYEE_ID), "permission_code": "departments.manage"})
    client.post("/api/v1/permission-delegations", json={"delegate_account_id": str(EMPLOYEE_ID), "permission_code": PRIORITY.value})
    twice = client.post("/api/v1/permission-delegations", json={"delegate_account_id": str(EMPLOYEE_ID), "permission_code": PRIORITY.value})
    missing = client.delete(f"/api/v1/permission-delegations/{uuid4()}")

    assert (not_delegable.status_code, not_delegable.json()["error_code"]) == (422, "permission_code_not_delegable")
    assert (twice.status_code, twice.json()["error_code"]) == (409, "permission_delegation_already_granted")
    assert (missing.status_code, missing.json()["error_code"]) == (404, "permission_delegation_not_found")


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER])
def test_nobody_but_the_tenant_admin_sees_employees_or_manages_delegations(client, authenticated, account_type) -> None:
    authenticated.account = account_with(account_type)

    responses = [
        client.get("/api/v1/employees"),
        client.get("/api/v1/permission-delegations"),
        client.post("/api/v1/permission-delegations", json={"delegate_account_id": str(EMPLOYEE_ID), "permission_code": PRIORITY.value}),
    ]

    assert [response.status_code for response in responses] == [403, 403, 403]
