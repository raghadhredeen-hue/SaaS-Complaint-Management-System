"""In-memory `complaints` rows for the employee deactivation tests (FR-06).

Sprint 1 (account management): only what deactivation reads, the count of the unclosed complaints assigned to an
employee (`UnclosedAssignedComplaintCounter`). The rest of the `complaints` row interfaces returns with the
complaints' sprints (3 to 6).
"""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from core_service.complaint_lifecycle.complaint_enums import (
    ComplaintStatus,
    DepartmentRoutingState,
    PriorityAssignmentState,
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
    possible_duplicate_of_complaint_id: UUID | None = None
    complaint_type_id: UUID | None = None


class InMemoryComplaintRecordRepository:
    def __init__(self) -> None:
        self.complaints: dict[UUID, StoredComplaint] = {}

    def add_complaint(self, **values: object) -> StoredComplaint:
        complaint = StoredComplaint(
            complaint_id=values.pop("complaint_id", uuid4()),
            customer_account_id=values.pop("customer_account_id", uuid4()),
            **values,
        )
        self.complaints[complaint.complaint_id] = complaint
        return complaint

    def _stored(self, complaint_id: UUID) -> StoredComplaint:
        return self.complaints[complaint_id]

    def assign_employee(self, complaint_id: UUID, employee_account_id: UUID) -> None:
        self._stored(complaint_id).assigned_employee_account_id = employee_account_id

    def count_unclosed_complaints_assigned_to(self, employee_account_id: UUID) -> int:
        return sum(
            1 for complaint in self.complaints.values()
            if complaint.assigned_employee_account_id == employee_account_id and complaint.status is not ComplaintStatus.CLOSED
        )
