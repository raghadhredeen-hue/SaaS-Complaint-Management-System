"""What the listing and the details screens read about a complaint, independent of any database."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from core_service.complaint_lifecycle.complaint_enums import (
    ComplaintStatus,
    DepartmentRoutingState,
    PriorityAssignmentState,
)


ComplaintExtractedDetailKind = Literal["date", "amount", "number"]


@dataclass(frozen=True, slots=True)
class ComplaintExtractedDetail:
    """A date, an amount or a number the complaint's text mentions, as the customer wrote it (FR-40)."""

    detail_kind: ComplaintExtractedDetailKind
    detail_text: str


@dataclass(frozen=True, slots=True)
class PossibleDuplicateOf:
    """The earlier complaint of the same customer this one looks like (similar text, the staff only)."""

    complaint_id: UUID
    reference_number: str


@dataclass(frozen=True, slots=True)
class ComplaintSummary:
    complaint_id: UUID
    reference_number: str
    customer_account_id: UUID
    complaint_title: str
    complaint_description: str
    status: ComplaintStatus
    department_routing_state: DepartmentRoutingState
    department_id: UUID | None
    priority_assignment_state: PriorityAssignmentState
    priority_level_id: UUID | None
    resolution_summary: str | None
    submitted_at: datetime
    assigned_employee_account_id: UUID | None = None
    due_date: date | None = None  # FR-34; staff only
    # FR-40, staff only: None until an analysis with the extraction step arrives; () when it found nothing.
    extracted_complaint_details: tuple[ComplaintExtractedDetail, ...] | None = None
    possible_duplicate_of: PossibleDuplicateOf | None = None  # staff only
    complaint_type_id: UUID | None = None  # D17: the type the customer chose, None when they chose none

    def is_overdue_on(self, tenant_today: date) -> bool:
        """Past its due date, in the tenant's calendar, and still open (not resolved or closed)."""
        return (
            self.due_date is not None
            and self.due_date < tenant_today
            and self.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED)
        )

    @property
    def visibility_facts(self) -> "ComplaintVisibilityFacts":
        return ComplaintVisibilityFacts(self.complaint_id, self.customer_account_id, self.assigned_employee_account_id)


@dataclass(frozen=True, slots=True)
class ComplaintVisibilityFacts:
    """What the visibility rule needs to know about one complaint (`complaint_visibility_scope.py`)."""

    complaint_id: UUID
    customer_account_id: UUID
    assigned_employee_account_id: UUID | None


@dataclass(frozen=True, slots=True)
class NewComplaint:
    """What complaint submission stores. Status `new`; department and priority await the analysis."""

    complaint_id: UUID
    reference_number: str
    customer_account_id: UUID
    complaint_title: str
    complaint_description: str
    complaint_type_id: UUID | None = None  # D17


@dataclass(frozen=True, slots=True)
class ComplaintFormAnswers:
    """The form version a complaint was submitted with and its answers by field key (FR-09).

    Kept in the Document Database, one document per complaint; a complaint without a form has none.
    """

    form_version_id: UUID
    form_answers: dict[str, str | int | float]


@dataclass(frozen=True, slots=True)
class CustomerNotificationContact:
    email: str
    display_name: str
    preferred_language: str
    reference_number: str


@dataclass(frozen=True, slots=True)
class ComplaintDueDateFacts:
    """What the due date rule needs to know about one complaint (FR-34, `complaint_due_date_management.py`)."""

    due_date: date | None
    due_date_set_manually: bool
    submitted_at: datetime

