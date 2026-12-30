from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import get_complaint_visibility_check
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.authentication.permission_catalog import PermissionCode
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
    get_complaint_resolution,
    get_complaint_status_transition_listing_query,
    get_complaint_status_transition_recorder,
)
from core_service.repositories.complaint_lifecycle.complaint_status_transition_listing_query import (
    ComplaintStatusTransitionListingQuery,
)
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_account_and_settings_readers import InMemoryAccountDisplayNameReader

EMPLOYEE = account_with(
    AccountType.TENANT_EMPLOYEE,
    PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD,
    PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT,
)


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = EMPLOYEE
    return authenticated


@pytest.fixture
def client(authenticated, recorder, resolution, complaints, status_transition_repository) -> TestClient:
    application = http_test_application(authenticated, {
        get_complaint_status_transition_recorder: lambda: recorder,
        get_complaint_resolution: lambda: resolution,
        get_complaint_status_transition_listing_query: lambda: ComplaintStatusTransitionListingQuery(
            ComplaintVisibilityCheck(complaints), status_transition_repository,
            InMemoryAccountDisplayNameReader({EMPLOYEE.account_id: "موظف الدعم"}),
        ),
        get_complaint_visibility_check: lambda: ComplaintVisibilityCheck(complaints),
    })
    return TestClient(application)


def _assigned_to_employee(complaints, **values):
    """Only the assigned employee acts on a complaint (FR-17), so these tests assign it to EMPLOYEE first."""
    return complaints.add_complaint(assigned_employee_account_id=EMPLOYEE.account_id, **values)


def _transitions_path(complaint_id) -> str:
    return f"/api/v1/complaints/{complaint_id}/status-transitions"


def test_rules_tell_the_frontend_what_each_transition_needs(client) -> None:
    response = client.get("/api/v1/complaint-status-transition-rules")

    assert response.status_code == 200
    rules = {(rule["previous_status"], rule["new_status"]): rule["required_inputs"] for rule in response.json()}
    assert rules[("resolved", "in_progress")] == ["transition_reason"]
    assert rules[("in_progress", "resolved")] == ["resolution_summary"]


def test_recording_a_transition_returns_who_when_and_why(client, complaints) -> None:
    complaint = _assigned_to_employee(complaints)

    response = client.post(_transitions_path(complaint.complaint_id), json={"new_status": "in_progress"})

    assert response.status_code == 201
    body = response.json()
    assert (body["previous_status"], body["new_status"]) == ("new", "in_progress")
    assert body["changed_by_account_id"] == str(EMPLOYEE.account_id)
    assert set(body) == {
        "complaint_status_transition_id", "previous_status", "new_status",
        "changed_by_account_id", "changed_by_display_name", "changed_at", "transition_reason",
    }


@pytest.mark.parametrize(
    ("current_status", "request_body", "http_status", "error_code"),
    [
        (ComplaintStatus.RESOLVED, {"new_status": "in_progress"}, 422, "complaint_status_transition_reason_missing"),
        (ComplaintStatus.NEW, {"new_status": "resolved"}, 409, "complaint_status_transition_not_allowed"),
        (ComplaintStatus.IN_PROGRESS, {"new_status": "resolved"}, 409, "complaint_resolution_required_for_resolved_status"),
    ],
    ids=["reopen_without_reason", "skip_in_progress", "resolve_without_summary"],
)
def test_refused_transitions_answer_with_their_error_code(
    client, complaints, current_status, request_body, http_status, error_code
) -> None:
    complaint = _assigned_to_employee(complaints, status=current_status)

    response = client.post(_transitions_path(complaint.complaint_id), json=request_body)

    assert response.status_code == http_status
    assert response.json()["error_code"] == error_code
    assert complaint.status is current_status


def test_reopening_with_a_reason_is_accepted(client, complaints) -> None:
    complaint = _assigned_to_employee(complaints, status=ComplaintStatus.CLOSED)

    response = client.post(
        _transitions_path(complaint.complaint_id),
        json={"new_status": "in_progress", "transition_reason": "الزبون أعاد التواصل"},
    )

    assert response.status_code == 201
    assert response.json()["transition_reason"] == "الزبون أعاد التواصل"


def test_resolution_then_the_customer_sees_statuses_and_times_only(client, authenticated, complaints) -> None:
    complaint = _assigned_to_employee(complaints, status=ComplaintStatus.IN_PROGRESS)
    resolved = client.post(
        f"/api/v1/complaints/{complaint.complaint_id}/resolution", json={"resolution_summary": "استُبدل الجهاز"}
    )
    assert resolved.status_code == 201

    authenticated.account = account_with(AccountType.CUSTOMER, account_id=complaint.customer_account_id)
    transitions = client.get(_transitions_path(complaint.complaint_id))

    assert transitions.status_code == 200
    assert transitions.json() == [{
        "complaint_status_transition_id": resolved.json()["complaint_status_transition_id"],
        "previous_status": "in_progress", "new_status": "resolved", "changed_at": resolved.json()["changed_at"],
    }]


def test_another_customer_is_told_the_complaint_does_not_exist(client, authenticated, complaints) -> None:
    complaint = _assigned_to_employee(complaints)
    authenticated.account = account_with(AccountType.CUSTOMER)

    response = client.get(_transitions_path(complaint.complaint_id))

    assert response.status_code == 404
    assert response.json()["error_code"] == "complaint_not_found"


def test_a_customer_cannot_change_a_status(client, authenticated, complaints) -> None:
    complaint = _assigned_to_employee(complaints)
    authenticated.account = account_with(AccountType.CUSTOMER, account_id=complaint.customer_account_id)

    response = client.post(_transitions_path(complaint.complaint_id), json={"new_status": "closed"})

    assert response.status_code == 403


def test_transition_of_an_unknown_complaint_is_not_found(client) -> None:
    response = client.post(_transitions_path(uuid4()), json={"new_status": "in_progress"})

    assert response.status_code == 404


def test_a_reason_longer_than_1000_characters_is_refused(client, complaints) -> None:
    complaint = _assigned_to_employee(complaints, status=ComplaintStatus.RESOLVED)

    response = client.post(
        _transitions_path(complaint.complaint_id), json={"new_status": "in_progress", "transition_reason": "x" * 1001}
    )

    assert response.status_code == 422


def test_staff_see_the_name_of_who_made_each_transition(client, complaints) -> None:
    complaint = _assigned_to_employee(complaints)
    client.post(_transitions_path(complaint.complaint_id), json={"new_status": "in_progress"})

    [entry] = client.get(_transitions_path(complaint.complaint_id)).json()

    assert entry["changed_by_display_name"] == "موظف الدعم"


def test_an_employee_cannot_act_on_a_complaint_not_assigned_to_them(client, complaints) -> None:
    complaint = complaints.add_complaint(status=ComplaintStatus.IN_PROGRESS, assigned_employee_account_id=uuid4())

    moved = client.post(_transitions_path(complaint.complaint_id), json={"new_status": "resolved"})
    resolved = client.post(
        f"/api/v1/complaints/{complaint.complaint_id}/resolution", json={"resolution_summary": "حُلّت"}
    )
    transitions = client.get(_transitions_path(complaint.complaint_id))

    assert [moved.status_code, resolved.status_code, transitions.status_code] == [404, 404, 404]
    assert complaint.status is ComplaintStatus.IN_PROGRESS


def test_an_employee_cannot_act_on_an_unassigned_complaint(client, complaints) -> None:
    complaint = complaints.add_complaint()

    assert client.post(_transitions_path(complaint.complaint_id), json={"new_status": "in_progress"}).status_code == 404
    assert client.get(_transitions_path(complaint.complaint_id)).status_code == 404


def test_the_tenant_admin_acts_on_every_complaint_assigned_or_not(client, authenticated, complaints) -> None:
    unassigned = complaints.add_complaint()
    assigned_to_someone = complaints.add_complaint(assigned_employee_account_id=uuid4())
    authenticated.account = account_with(AccountType.TENANT_ADMIN)

    responses = [
        client.post(_transitions_path(complaint.complaint_id), json={"new_status": "in_progress"})
        for complaint in (unassigned, assigned_to_someone)
    ]

    assert [response.status_code for response in responses] == [201, 201]
