"""Small interfaces on the `complaints` row, one per writer or reader (ISP, D15).

Each one sees only the columns it needs: the priority writer cannot change the
status, the status writer cannot change the priority, and the department
routing writer can change neither, and the assignment writer changes only
the assigned employee. `lock_*` methods take
a row lock until the transaction ends, so two writers of the same column on the
same complaint run one after the other.
"""

from datetime import date, datetime
from collections.abc import Iterable
from typing import TYPE_CHECKING, Protocol
from uuid import UUID

from core_service.complaint_lifecycle.complaint_enums import (
    ComplaintStatus,
    DepartmentRoutingState,
    PriorityAssignmentState,
)
from core_service.complaint_lifecycle.complaint_listing_criteria import ComplaintListingCriteria, ComplaintListingPage
from core_service.complaint_lifecycle.complaint_summary import (
    ComplaintExtractedDetail,
    ComplaintFormAnswers,
    ComplaintDueDateFacts,
    ComplaintSummary,
    NewComplaint,
)

if TYPE_CHECKING:
    from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityScope


class ComplaintPriorityAssignmentWriter(Protocol):
    def lock_priority_assignment_state(self, complaint_id: UUID) -> PriorityAssignmentState:
        """Raises `ComplaintNotFound` when the complaint does not exist."""
        ...

    def assign_priority_level(
        self,
        complaint_id: UUID,
        priority_level_id: UUID,
        priority_assignment_state: PriorityAssignmentState,
    ) -> None: ...


class ComplaintCurrentStatusWriter(Protocol):
    """Used only by `ComplaintStatusTransitionRecorder` (ADR-015)."""

    def lock_current_status(self, complaint_id: UUID) -> ComplaintStatus:
        """Raises `ComplaintNotFound` when the complaint does not exist."""
        ...

    def set_current_status(self, complaint_id: UUID, new_status: ComplaintStatus) -> None: ...


class ComplaintResolutionSummaryWriter(Protocol):
    def record_resolution_summary(self, complaint_id: UUID, resolution_summary: str) -> None: ...


class ComplaintRegistrationWriter(Protocol):
    """Used only by complaint submission (FR-10)."""

    def allocate_reference_number(self) -> str: ...

    def add_new_complaint(self, new_complaint: NewComplaint) -> None: ...


class ComplaintFormAnswersReader(Protocol):
    """The answers of the complaint form (FR-09), kept in the Document Database, not in the `complaints` row."""

    def find_complaint_form_answers(self, complaint_id: UUID) -> ComplaintFormAnswers | None:
        """None when the complaint was submitted without a form (or does not exist)."""
        ...

    def find_complaint_form_answers_of(self, complaint_ids: Iterable[UUID]) -> dict[UUID, ComplaintFormAnswers]:
        """The answers of each complaint that has some, by complaint (the export reads them at once)."""
        ...


class ComplaintFormAnswersWriter(Protocol):
    def add_complaint_form_answers(self, complaint_id: UUID, answers: ComplaintFormAnswers) -> None:
        """Once per complaint, after the complaint is saved."""
        ...


class ComplaintDepartmentRoutingWriter(Protocol):
    """Used only by `ComplaintDepartmentRouting`, the only writer of a complaint's department."""

    def lock_department_routing_state(self, complaint_id: UUID) -> DepartmentRoutingState:
        """Raises `ComplaintNotFound` when the complaint does not exist."""
        ...

    def route_to_department(
        self, complaint_id: UUID, department_id: UUID | None, department_routing_state: DepartmentRoutingState
    ) -> None: ...


class ComplaintExtractedDetailsWriter(Protocol):
    """Used only by `AiAnalysisResultApplication` (FR-40): replaces the details, so a re-delivered result changes nothing."""

    def record_extracted_complaint_details(self, complaint_id: UUID, details: tuple[ComplaintExtractedDetail, ...]) -> None: ...


class ComplaintAssignmentWriter(Protocol):
    """Used only by `ComplaintAssignment` (FR-17)."""

    def assign_employee(self, complaint_id: UUID, employee_account_id: UUID) -> None:
        """Raises `ComplaintNotFound` when the complaint does not exist."""
        ...


class ComplaintUnassignmentWriter(Protocol):
    def unassign_employee(self, complaint_id: UUID) -> None:
        """A reopened complaint whose employee is inactive loses its assignment (FR-06)."""
        ...


class UnclosedAssignedComplaintCounter(Protocol):
    def count_unclosed_complaints_assigned_to(self, employee_account_id: UUID) -> int:
        """Its assigned complaints that are new, in progress or resolved (an employee's deactivation, FR-06)."""
        ...


class ComplaintSummaryReader(Protocol):
    def list_complaint_summaries(
        self, visibility_scope: "ComplaintVisibilityScope", criteria: ComplaintListingCriteria
    ) -> ComplaintListingPage:
        """One page of the complaints the scope allows and the criteria match (both applied in the query)."""
        ...

    def find_complaint_summary(self, complaint_id: UUID) -> ComplaintSummary | None: ...


class ComplaintAwaitingAnalysisReader(Protocol):
    def list_complaint_ids_awaiting_analysis(self, submitted_before: datetime) -> list[UUID]:
        """Complaints still waiting for their priority from the analysis, oldest first."""
        ...


class ComplaintDueDateWriter(Protocol):
    def lock_complaint_due_date(self, complaint_id: UUID) -> ComplaintDueDateFacts:
        """The complaint's due date facts, with the complaint locked until the transaction ends."""
        ...

    def write_complaint_due_date(self, complaint_id: UUID, due_date: date | None, set_manually: bool) -> None: ...
