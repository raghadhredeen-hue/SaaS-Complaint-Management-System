"""FR-40: the details the analysis extracted are kept with the complaint, and only the staff see them.

Sprint 4 (automatic analysis): the staff's response has no due date or overdue flag until Sprint 5, so it is built
without the tenant's today.
"""

from uuid import uuid4

from message_broker import AIAnalysisCompleted, ExtractedComplaintDetail

from core_service.authentication.account_type import AccountType
from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.complaint_lifecycle.complaint_summary import ComplaintExtractedDetail, PossibleDuplicateOf
from core_service.complaint_search_and_reporting.complaint_search_and_reporting_schemas import (
    ComplaintForStaffResponse,
    complaint_response_for,
)
from core_service.event_publisher_consumer.ai_analysis_result_application import AiAnalysisResultApplication
from core_service.tests.http_test_application import account_with
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import _summary_of
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository

DETAILS = [
    ExtractedComplaintDetail(detail_kind="number", detail_text="4567891"),
    ExtractedComplaintDetail(detail_kind="amount", detail_text="150000 ليرة"),
    ExtractedComplaintDetail(detail_kind="date", detail_text="2026/12/09"),
]


def _application(complaints, priority_assignment) -> AiAnalysisResultApplication:
    return AiAnalysisResultApplication(
        ComplaintDepartmentRouting(complaints, InMemoryDepartmentRepository([]), priority_assignment._domain_event_dispatcher),
        priority_assignment, complaint_extracted_details_writer=complaints,
    )


def _result(complaint_id, priority_assignment, details) -> AIAnalysisCompleted:
    return AIAnalysisCompleted(
        tenant_id=uuid4(), complaint_id=complaint_id, is_unclassified=True,
        priority_level_id=priority_assignment._priority_level_reader.get_fallback_priority_level().priority_level_id,
        priority_assessment_failed=False, extracted_complaint_details=details,
    )


def test_the_details_of_a_result_are_kept_in_order_and_a_redelivery_changes_nothing(complaints, priority_assignment) -> None:
    complaint = complaints.add_complaint()
    application = _application(complaints, priority_assignment)

    application.apply_ai_analysis_result(_result(complaint.complaint_id, priority_assignment, DETAILS))
    application.apply_ai_analysis_result(_result(complaint.complaint_id, priority_assignment, DETAILS))

    assert complaints.find_complaint_summary(complaint.complaint_id).extracted_complaint_details == (
        ComplaintExtractedDetail("number", "4567891"),
        ComplaintExtractedDetail("amount", "150000 ليرة"),
        ComplaintExtractedDetail("date", "2026/12/09"),
    )


def test_a_result_that_found_nothing_keeps_an_empty_list(complaints, priority_assignment) -> None:
    complaint = complaints.add_complaint()

    _application(complaints, priority_assignment).apply_ai_analysis_result(_result(complaint.complaint_id, priority_assignment, []))

    assert complaints.find_complaint_summary(complaint.complaint_id).extracted_complaint_details == ()


def test_a_result_without_the_step_leaves_the_details_unknown(complaints, priority_assignment) -> None:
    complaint = complaints.add_complaint()

    _application(complaints, priority_assignment).apply_ai_analysis_result(_result(complaint.complaint_id, priority_assignment, None))

    assert complaints.find_complaint_summary(complaint.complaint_id).extracted_complaint_details is None


def test_the_staff_see_the_details_and_the_possible_duplicate_and_the_customer_sees_neither(complaints) -> None:
    original = complaints.add_complaint(reference_number="C-000001")
    complaint = complaints.add_complaint(
        reference_number="C-000002",
        extracted_complaint_details=(ComplaintExtractedDetail("amount", "25 دولار"),),
        possible_duplicate_of_complaint_id=original.complaint_id,
    )
    summary = complaints.find_complaint_summary(complaint.complaint_id)

    staff = complaint_response_for(account_with(AccountType.TENANT_ADMIN), summary)
    customer = complaint_response_for(account_with(AccountType.CUSTOMER), summary)

    assert isinstance(staff, ComplaintForStaffResponse)
    assert [(item.detail_kind, item.detail_text) for item in staff.extracted_complaint_details] == [("amount", "25 دولار")]
    assert (staff.possible_duplicate_of.complaint_id, staff.possible_duplicate_of.reference_number) == (
        original.complaint_id, "C-000001",
    )
    assert summary.possible_duplicate_of == PossibleDuplicateOf(original.complaint_id, "C-000001")
    assert "extracted_complaint_details" not in customer.model_dump()
    assert "possible_duplicate_of" not in customer.model_dump()


def test_a_complaint_without_details_or_duplicate_shows_none_to_the_staff(complaints) -> None:
    summary = _summary_of(complaints.add_complaint())

    staff = complaint_response_for(account_with(AccountType.TENANT_ADMIN), summary)

    assert (staff.extracted_complaint_details, staff.possible_duplicate_of) == (None, None)
