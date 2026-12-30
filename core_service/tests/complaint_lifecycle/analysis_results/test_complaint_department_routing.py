"""The complaint's department comes only from the tenant's own departments (FR-12, FR-14), and every change is announced for the audit log."""

from uuid import uuid4

import pytest

from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintDepartmentNotAssignable
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintRoutedToDepartment
from core_service.complaint_lifecycle.complaint_enums import DepartmentRoutingState
from core_service.tenant_setup.department import Department
from core_service.tests.domain_event_recording import dispatcher_recording_every_event
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository

BILLING = Department(uuid4(), "الفوترة", "Billing", "", True)
CLOSED = Department(uuid4(), "مغلق", "Closed", "", False)
TENANT_ADMIN_ID = uuid4()


@pytest.fixture
def complaints() -> InMemoryComplaintRecordRepository:
    return InMemoryComplaintRecordRepository()


@pytest.fixture
def dispatched_events() -> list[object]:
    return []


@pytest.fixture
def routing(complaints, dispatched_events) -> ComplaintDepartmentRouting:
    return ComplaintDepartmentRouting(
        complaints, InMemoryDepartmentRepository([BILLING, CLOSED]), dispatcher_recording_every_event(dispatched_events)
    )


def test_the_ai_suggestion_routes_the_complaint(routing, complaints) -> None:
    complaint = complaints.add_complaint()

    routing.route_from_ai_analysis(complaint.complaint_id, BILLING.department_id, is_unclassified=False)

    assert (complaint.department_id, complaint.department_routing_state) == (BILLING.department_id, DepartmentRoutingState.ROUTED_BY_AI)


@pytest.mark.parametrize(("suggested", "is_unclassified"), [(None, True), (uuid4(), False)], ids=["below_threshold", "not_a_tenant_department"])
def test_an_unclassified_or_foreign_suggestion_goes_to_manual_review(routing, complaints, suggested, is_unclassified) -> None:
    complaint = complaints.add_complaint()

    routing.route_from_ai_analysis(complaint.complaint_id, suggested, is_unclassified)

    assert (complaint.department_id, complaint.department_routing_state) == (None, DepartmentRoutingState.UNCLASSIFIED_NEEDS_REVIEW)


def test_a_late_ai_result_never_replaces_a_person_s_choice(routing, complaints) -> None:
    complaint = complaints.add_complaint()
    routing.route_manually(complaint.complaint_id, BILLING.department_id, TENANT_ADMIN_ID)

    applied = routing.route_from_ai_analysis(complaint.complaint_id, None, is_unclassified=True)

    assert applied is False
    assert complaint.department_routing_state is DepartmentRoutingState.ROUTED_MANUALLY


@pytest.mark.parametrize("department_id", [CLOSED.department_id, uuid4()], ids=["inactive", "unknown"])
def test_a_person_can_only_choose_an_active_department_of_the_tenant(routing, complaints, department_id) -> None:
    complaint = complaints.add_complaint()

    with pytest.raises(ComplaintDepartmentNotAssignable):
        routing.route_manually(complaint.complaint_id, department_id, TENANT_ADMIN_ID)
    assert complaint.department_id is None


def test_an_overdue_analysis_sends_the_complaint_to_review_unless_a_result_came_first(routing, complaints) -> None:
    waiting, routed = complaints.add_complaint(), complaints.add_complaint()
    routing.route_from_ai_analysis(routed.complaint_id, BILLING.department_id, is_unclassified=False)

    assert routing.mark_unclassified_for_overdue_analysis(waiting.complaint_id) is True
    assert routing.mark_unclassified_for_overdue_analysis(routed.complaint_id) is False
    assert waiting.department_routing_state is DepartmentRoutingState.UNCLASSIFIED_NEEDS_REVIEW
    assert routed.department_id == BILLING.department_id


def test_every_change_is_announced_with_who_made_it_and_an_ignored_result_is_not(routing, complaints, dispatched_events) -> None:
    complaint = complaints.add_complaint()

    routing.route_from_ai_analysis(complaint.complaint_id, None, is_unclassified=True)
    routing.route_manually(complaint.complaint_id, BILLING.department_id, TENANT_ADMIN_ID)
    routing.route_from_ai_analysis(complaint.complaint_id, BILLING.department_id, is_unclassified=False)

    assert dispatched_events == [
        ComplaintRoutedToDepartment(complaint.complaint_id, None, DepartmentRoutingState.UNCLASSIFIED_NEEDS_REVIEW, None),
        ComplaintRoutedToDepartment(
            complaint.complaint_id, BILLING.department_id, DepartmentRoutingState.ROUTED_MANUALLY, TENANT_ADMIN_ID
        ),
    ]


def test_a_refused_choice_announces_nothing(routing, complaints, dispatched_events) -> None:
    complaint = complaints.add_complaint()

    with pytest.raises(ComplaintDepartmentNotAssignable):
        routing.route_manually(complaint.complaint_id, CLOSED.department_id, TENANT_ADMIN_ID)

    assert dispatched_events == []
