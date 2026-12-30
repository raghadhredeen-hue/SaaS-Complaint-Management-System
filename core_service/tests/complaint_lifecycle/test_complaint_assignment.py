"""Assigning a complaint to one employee (FR-17, basic version): the tenant admin assigns, and only that employee then sees it.

Each assignment is announced with who made it, for the audit log (FR-23).
"""

from datetime import date
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import get_complaint_visibility_check
from core_service.authentication.authentication_domain_errors import AccountIsNotAnActiveTenantEmployee
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.authentication.user_accounts.active_tenant_employee_check import ActiveTenantEmployeeCheck
from core_service.complaint_lifecycle.complaint_assignment import ComplaintAssignment
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintAssignedToEmployee
from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import get_complaint_assignment
from core_service.complaint_search_and_reporting.complaint_search_and_reporting_dependencies import (
    get_complaint_listing_query,
)
from core_service.repositories.complaint_search_and_reporting.complaint_listing_query import ComplaintListingQuery
from core_service.tenant_setup.tenant_setup_dependencies import get_tenant_today
from core_service.tests.domain_event_recording import dispatcher_recording_every_event
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryUserAccountRepository,
    user_account,
)

BILLING_EMPLOYEE_ID, SUPPORT_EMPLOYEE_ID, INACTIVE_EMPLOYEE_ID, CUSTOMER_ID = uuid4(), uuid4(), uuid4(), uuid4()
ACCOUNTS = InMemoryUserAccountRepository([
    user_account(BILLING_EMPLOYEE_ID, AccountType.TENANT_EMPLOYEE, "موظف الفوترة"),
    user_account(SUPPORT_EMPLOYEE_ID, AccountType.TENANT_EMPLOYEE, "موظف الدعم"),
    user_account(INACTIVE_EMPLOYEE_ID, AccountType.TENANT_EMPLOYEE, "موظف سابق", is_active=False),
    user_account(CUSTOMER_ID, AccountType.CUSTOMER, "زبون"),
])


@pytest.fixture
def dispatched_events() -> list[object]:
    return []


@pytest.fixture
def assignment(complaints, dispatched_events) -> ComplaintAssignment:
    return ComplaintAssignment(complaints, ActiveTenantEmployeeCheck(ACCOUNTS), dispatcher_recording_every_event(dispatched_events))


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(AccountType.TENANT_ADMIN)
    return authenticated


@pytest.fixture
def client(authenticated, complaints, assignment) -> TestClient:
    return TestClient(http_test_application(authenticated, {
        get_complaint_assignment: lambda: assignment,
        get_complaint_visibility_check: lambda: ComplaintVisibilityCheck(complaints),
        get_complaint_listing_query: lambda: ComplaintListingQuery(complaints),
        get_tenant_today: lambda: date(2026, 11, 25),
    }))


def _assign(client, complaint_id, employee_id):
    return client.put(f"/api/v1/complaints/{complaint_id}/assignment", json={"assigned_employee_account_id": str(employee_id)})


def _listed_by(client, authenticated, employee_id) -> list[str]:
    authenticated.account = account_with(AccountType.TENANT_EMPLOYEE, account_id=employee_id)
    return [item["complaint_id"] for item in client.get("/api/v1/complaints").json()["complaints"]]


def test_the_tenant_admin_assigns_and_only_the_assigned_employee_then_sees_the_complaint(client, authenticated, complaints) -> None:
    complaint = complaints.add_complaint()

    assert _assign(client, complaint.complaint_id, BILLING_EMPLOYEE_ID).status_code == 204

    assert _listed_by(client, authenticated, BILLING_EMPLOYEE_ID) == [str(complaint.complaint_id)]
    assert _listed_by(client, authenticated, SUPPORT_EMPLOYEE_ID) == []


def test_assigning_again_moves_the_complaint_to_the_new_employee(client, authenticated, complaints, dispatched_events) -> None:
    complaint = complaints.add_complaint(assigned_employee_account_id=BILLING_EMPLOYEE_ID)
    admin_id = authenticated.account.account_id

    _assign(client, complaint.complaint_id, SUPPORT_EMPLOYEE_ID)

    assert dispatched_events == [ComplaintAssignedToEmployee(complaint.complaint_id, SUPPORT_EMPLOYEE_ID, admin_id)]

    assert _listed_by(client, authenticated, SUPPORT_EMPLOYEE_ID) == [str(complaint.complaint_id)]
    assert _listed_by(client, authenticated, BILLING_EMPLOYEE_ID) == []


@pytest.mark.parametrize("account_id", [INACTIVE_EMPLOYEE_ID, CUSTOMER_ID, uuid4()], ids=["inactive", "customer", "unknown"])
def test_only_an_active_employee_of_the_tenant_can_be_assigned(assignment, complaints, dispatched_events, account_id) -> None:
    complaint = complaints.add_complaint()

    with pytest.raises(AccountIsNotAnActiveTenantEmployee):
        assignment.assign_complaint_to_employee(complaint.complaint_id, account_id, uuid4())
    assert complaint.assigned_employee_account_id is None
    assert dispatched_events == []


def test_a_refused_assignment_answers_422_with_its_code(client, complaints) -> None:
    response = _assign(client, complaints.add_complaint().complaint_id, CUSTOMER_ID)

    assert response.status_code == 422
    assert response.json()["error_code"] == "account_is_not_an_active_tenant_employee"


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER])
def test_nobody_but_the_tenant_admin_assigns(client, authenticated, complaints, account_type) -> None:
    complaint = complaints.add_complaint(assigned_employee_account_id=BILLING_EMPLOYEE_ID, customer_account_id=CUSTOMER_ID)
    authenticated.account = account_with(account_type, account_id=BILLING_EMPLOYEE_ID if account_type is AccountType.TENANT_EMPLOYEE else CUSTOMER_ID)

    assert _assign(client, complaint.complaint_id, SUPPORT_EMPLOYEE_ID).status_code == 403
    assert complaint.assigned_employee_account_id == BILLING_EMPLOYEE_ID


def test_assigning_a_missing_complaint_is_not_found(client) -> None:
    assert _assign(client, uuid4(), BILLING_EMPLOYEE_ID).status_code == 404
