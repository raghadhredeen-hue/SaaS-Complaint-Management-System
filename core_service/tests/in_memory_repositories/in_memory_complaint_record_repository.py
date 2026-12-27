"""In-memory implementation of the `complaints` row interfaces (`complaint_record_repository_protocols.py`).

Search here is a plain case-insensitive "contains" on the reference number, the
title and the description: the Arabic normalization is a PostgreSQL function, so
its behaviour is tested on PostgreSQL (`test_complaint_search_on_postgresql.py`).

Sprint 3 (complaint submission): what submission, the visibility check and the customer's list read and write, and
the assignment and count that an employee's deactivation tests use (FR-06). Search and filters, routing, priority,
status, resolution, due dates, details, export and notification contacts return with Sprints 4 to 6.
"""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintNotFound
from core_service.complaint_lifecycle.complaint_enums import (
    ComplaintStatus,
    DepartmentRoutingState,
    PriorityAssignmentState,
)
from core_service.complaint_lifecycle.complaint_listing_criteria import (
    COMPLAINT_LISTING_PAGE_SIZE,
    ComplaintListingCriteria,
    ComplaintListingOrder,
    ComplaintListingPage,
)
from core_service.complaint_lifecycle.complaint_reference_number import format_reference_number
from core_service.complaint_lifecycle.complaint_summary import (
    ComplaintExtractedDetail,
    ComplaintSummary,
    ComplaintVisibilityFacts,
    NewComplaint,
    PossibleDuplicateOf,
)


@dataclass
class StoredComplaint:
    complaint_id: UUID
    customer_account_id: UUID
    reference_number: str = "C-000000"
    complaint_title: str = "عنوان"
    complaint_description: str = "وصف"
    status: ComplaintStatus = ComplaintStatus.NEW
    department_routing_state: DepartmentRoutingState = DepartmentRoutingState.AWAITING_ANALYSIS
    department_id: UUID | None = None
    priority_assignment_state: PriorityAssignmentState = PriorityAssignmentState.AWAITING_ANALYSIS
    priority_level_id: UUID | None = None
    resolution_summary: str | None = None
    submitted_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    assigned_employee_account_id: UUID | None = None
    due_date: date | None = None
    due_date_set_manually: bool = False
    extracted_complaint_details: tuple[ComplaintExtractedDetail, ...] | None = None
    possible_duplicate_of_complaint_id: UUID | None = None
    complaint_type_id: UUID | None = None


class InMemoryComplaintRecordRepository:
    def __init__(self) -> None:
        self.complaints: dict[UUID, StoredComplaint] = {}
        self._reference_sequence = 0

    def add_complaint(self, **values: object) -> StoredComplaint:
        complaint = StoredComplaint(
            complaint_id=values.pop("complaint_id", uuid4()),
            customer_account_id=values.pop("customer_account_id", uuid4()),
            **values,
        )
        self.complaints[complaint.complaint_id] = complaint
        return complaint

    def _stored(self, complaint_id: UUID) -> StoredComplaint:
        if complaint_id not in self.complaints:
            raise ComplaintNotFound(complaint_id)
        return self.complaints[complaint_id]

    def allocate_reference_number(self) -> str:
        self._reference_sequence += 1
        return format_reference_number(self._reference_sequence)

    def add_new_complaint(self, new_complaint: NewComplaint) -> None:
        self.add_complaint(
            complaint_id=new_complaint.complaint_id,
            customer_account_id=new_complaint.customer_account_id,
            reference_number=new_complaint.reference_number,
            complaint_title=new_complaint.complaint_title,
            complaint_description=new_complaint.complaint_description,
            complaint_type_id=new_complaint.complaint_type_id,
        )

    def assign_employee(self, complaint_id: UUID, employee_account_id: UUID) -> None:
        self._stored(complaint_id).assigned_employee_account_id = employee_account_id

    def count_unclosed_complaints_assigned_to(self, employee_account_id: UUID) -> int:
        return sum(
            1 for complaint in self.complaints.values()
            if complaint.assigned_employee_account_id == employee_account_id and complaint.status is not ComplaintStatus.CLOSED
        )

    def find_complaint_visibility_facts(self, complaint_id: UUID) -> ComplaintVisibilityFacts | None:
        complaint = self.complaints.get(complaint_id)
        return _summary_of(complaint).visibility_facts if complaint else None

    def list_complaint_summaries(self, visibility_scope, criteria: ComplaintListingCriteria) -> ComplaintListingPage:
        ordered = [summary for summary, _complaint in self._listed(visibility_scope, criteria)]
        first = criteria.first_row_index
        return ComplaintListingPage(ordered[first:first + COMPLAINT_LISTING_PAGE_SIZE], len(ordered), criteria.page_number)

    def _listed(self, visibility_scope, criteria: ComplaintListingCriteria) -> list[tuple[ComplaintSummary, StoredComplaint]]:
        matching = [
            (_summary_of(complaint, self.complaints), complaint) for complaint in self.complaints.values()
            if visibility_scope.allows(_summary_of(complaint).visibility_facts)
        ]
        return sorted(
            matching,
            key=lambda item: (item[0].submitted_at, item[0].reference_number),
            reverse=criteria.order is ComplaintListingOrder.NEWEST_FIRST,
        )

    def find_complaint_summary(self, complaint_id: UUID) -> ComplaintSummary | None:
        complaint = self.complaints.get(complaint_id)
        return _summary_of(complaint, self.complaints) if complaint else None


def _summary_of(complaint: StoredComplaint, complaints: dict[UUID, StoredComplaint] | None = None) -> ComplaintSummary:
    """`complaints` names the possible duplicate's reference number; without it there is none."""
    original = (complaints or {}).get(complaint.possible_duplicate_of_complaint_id)
    return ComplaintSummary(
        complaint_id=complaint.complaint_id,
        reference_number=complaint.reference_number,
        customer_account_id=complaint.customer_account_id,
        complaint_title=complaint.complaint_title,
        complaint_description=complaint.complaint_description,
        status=complaint.status,
        department_routing_state=complaint.department_routing_state,
        department_id=complaint.department_id,
        priority_assignment_state=complaint.priority_assignment_state,
        priority_level_id=complaint.priority_level_id,
        resolution_summary=complaint.resolution_summary,
        submitted_at=complaint.submitted_at,
        assigned_employee_account_id=complaint.assigned_employee_account_id,
        due_date=complaint.due_date,
        extracted_complaint_details=complaint.extracted_complaint_details,
        possible_duplicate_of=PossibleDuplicateOf(original.complaint_id, original.reference_number) if original else None,
        complaint_type_id=complaint.complaint_type_id,
    )
