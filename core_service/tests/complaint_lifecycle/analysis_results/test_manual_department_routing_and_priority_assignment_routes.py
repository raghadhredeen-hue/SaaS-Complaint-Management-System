"""Setting a complaint's department or priority by hand (FR-13, FR-14) over HTTP.

The department is the tenant admin's. The priority level is the tenant admin's,
or an employee's the tenant admin delegated it to, and only on complaints that
employee can see (assigned to them).
"""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import get_complaint_visibility_check
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.authentication.permission_catalog import PermissionCode, permission_codes_for
from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.complaint_lifecycle.complaint_domain_events import (
    ComplaintPriorityLevelAssigned,
    ComplaintRoutedToDepartment,
)
from core_service.complaint_lifecycle.complaint_enums import DepartmentRoutingState, PriorityAssignmentState
from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
    get_complaint_department_routing,
    get_complaint_priority_assignment,
)
from core_service.complaint_lifecycle.complaint_priority_assignment import ComplaintPriorityAssignment
from core_service.tenant_setup.department import Department
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository

BILLING = Department(uuid4(), "الفوترة", "Billing", "", True)
EMPLOYEE_ID = uuid4()


def _employee(*, delegated: bool):
    delegated_codes = {PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN} if delegated else set()
    return account_with(
        AccountType.TENANT_EMPLOYEE,
        *permission_codes_for(AccountType.TENANT_EMPLOYEE, delegated_codes),
        account_id=EMPLOYEE_ID,
    )


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(AccountType.TENANT_ADMIN)
    return authenticated


@pytest.fixture
def client(authenticated, complaints, priority_levels, domain_event_dispatcher) -> TestClient:
    return TestClient(http_test_application(authenticated, {
        get_complaint_department_routing: lambda: ComplaintDepartmentRouting(
            complaints, InMemoryDepartmentRepository([BILLING]), domain_event_dispatcher
        ),
        get_complaint_priority_assignment: lambda: ComplaintPriorityAssignment(
            complaints, priority_levels, domain_event_dispatcher
        ),
        get_complaint_visibility_check: lambda: ComplaintVisibilityCheck(complaints),
    }))


def _route(client, complaint_id, department_id):
    return client.put(f"/api/v1/complaints/{complaint_id}/department", json={"department_id": str(department_id)})


def _set_priority(client, complaint_id, priority_level_id):
    return client.put(f"/api/v1/complaints/{complaint_id}/priority-level", json={"priority_level_id": str(priority_level_id)})


def test_the_tenant_admin_routes_an_unclassified_complaint_and_sets_its_priority(
    client, authenticated, complaints, level_id_named, dispatched_events
) -> None:
    complaint = complaints.add_complaint(department_routing_state=DepartmentRoutingState.UNCLASSIFIED_NEEDS_REVIEW)

    routed = _route(client, complaint.complaint_id, BILLING.department_id)
    prioritized = _set_priority(client, complaint.complaint_id, level_id_named("High"))

    assert [routed.status_code, prioritized.status_code] == [204, 204]
    assert (complaint.department_id, complaint.department_routing_state) == (BILLING.department_id, DepartmentRoutingState.ROUTED_MANUALLY)
    assert (complaint.priority_level_id, complaint.priority_assignment_state) == (level_id_named("High"), PriorityAssignmentState.ASSIGNED_MANUALLY)
    admin_id = authenticated.account.account_id  # the audit log learns who made each change
    assert dispatched_events == [
        ComplaintRoutedToDepartment(complaint.complaint_id, BILLING.department_id, DepartmentRoutingState.ROUTED_MANUALLY, admin_id),
        ComplaintPriorityLevelAssigned(
            complaint.complaint_id, level_id_named("High"), PriorityAssignmentState.ASSIGNED_MANUALLY, admin_id
        ),
    ]


def test_an_employee_without_the_delegation_cannot_set_the_priority_of_their_own_complaint(client, authenticated, complaints, level_id_named) -> None:
    complaint = complaints.add_complaint(assigned_employee_account_id=EMPLOYEE_ID)
    authenticated.account = _employee(delegated=False)

    response = _set_priority(client, complaint.complaint_id, level_id_named("High"))

    assert response.status_code == 403
    assert response.json()["details"] == {"required_permission_code": "complaint_priority_level.assign"}
    assert complaint.priority_level_id is None


def test_a_delegated_employee_sets_the_priority_of_a_complaint_assigned_to_them(client, authenticated, complaints, level_id_named) -> None:
    complaint = complaints.add_complaint(assigned_employee_account_id=EMPLOYEE_ID)
    authenticated.account = _employee(delegated=True)

    assert _set_priority(client, complaint.complaint_id, level_id_named("Low")).status_code == 204
    assert complaint.priority_assignment_state is PriorityAssignmentState.ASSIGNED_MANUALLY


def test_a_delegated_employee_cannot_reach_a_complaint_not_assigned_to_them(client, authenticated, complaints, level_id_named) -> None:
    complaint = complaints.add_complaint(assigned_employee_account_id=uuid4())
    authenticated.account = _employee(delegated=True)

    assert _set_priority(client, complaint.complaint_id, level_id_named("Low")).status_code == 404
    assert complaint.priority_level_id is None


def test_an_employee_never_routes_a_complaint_to_a_department_even_when_delegated(client, authenticated, complaints) -> None:
    complaint = complaints.add_complaint(assigned_employee_account_id=EMPLOYEE_ID)
    authenticated.account = _employee(delegated=True)

    assert _route(client, complaint.complaint_id, BILLING.department_id).status_code == 403


def test_only_an_active_level_of_the_tenant_can_be_set(client, complaints) -> None:
    complaint = complaints.add_complaint()

    response = _set_priority(client, complaint.complaint_id, uuid4())

    assert response.status_code == 422
    assert response.json()["error_code"] == "complaint_priority_level_not_assignable"


def test_a_customer_sets_neither(client, authenticated, complaints, level_id_named) -> None:
    complaint = complaints.add_complaint()
    authenticated.account = account_with(AccountType.CUSTOMER, account_id=complaint.customer_account_id)

    assert _set_priority(client, complaint.complaint_id, level_id_named("High")).status_code == 403
    assert _route(client, complaint.complaint_id, BILLING.department_id).status_code == 403
