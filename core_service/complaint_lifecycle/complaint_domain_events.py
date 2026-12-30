"""Domain events about a complaint. They never leave Core Service.

An account id that is None means the system made the change (the AI result or
the overdue analysis recovery), not a person.
"""

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from message_broker import ComplaintCreated

from core_service.complaint_lifecycle.complaint_enums import (
    ComplaintStatus,
    DepartmentRoutingState,
    PriorityAssignmentState,
)
from core_service.complaint_lifecycle.complaint_summary import ComplaintFormAnswers


@dataclass(frozen=True, slots=True)
class ComplaintSubmitted:
    """The customer submitted a new complaint (FR-10). The customer and the tenant admins are notified (FR-22)."""

    complaint_id: UUID
    reference_number: str
    complaint_title: str
    customer_account_id: UUID


@dataclass(frozen=True, slots=True)
class ComplaintFormAnswersSubmitted:
    """The complaint was submitted with the tenant's form (FR-09). Its answers are stored in the Document Database
    after the complaint's transaction commits (the complaint first, then its answers: the owner's decision)."""

    complaint_id: UUID
    form_answers: ComplaintFormAnswers


@dataclass(frozen=True, slots=True)
class ComplaintStatusTransitionRecorded:
    """One row was appended to `complaint_status_transitions` (ADR-015). `previous_status` is None at registration."""

    complaint_status_transition_id: UUID
    complaint_id: UUID
    previous_status: ComplaintStatus | None
    new_status: ComplaintStatus
    changed_by_account_id: UUID
    changed_at: datetime


@dataclass(frozen=True, slots=True)
class ComplaintAssignedToEmployee:
    """The tenant admin assigned the complaint to an employee, or to another one (FR-17)."""

    complaint_id: UUID
    assigned_employee_account_id: UUID
    assigned_by_account_id: UUID


@dataclass(frozen=True, slots=True)
class ComplaintUnassignedFromInactiveEmployee:
    """A closed complaint was reopened while its employee was inactive, so it lost its assignment (FR-06)."""

    complaint_id: UUID
    previous_employee_account_id: UUID
    changed_by_account_id: UUID


@dataclass(frozen=True, slots=True)
class ComplaintRoutedToDepartment:
    """The complaint's department was set (FR-12, FR-14). `department_id` is None when it goes to manual review."""

    complaint_id: UUID
    department_id: UUID | None
    department_routing_state: DepartmentRoutingState
    routed_by_account_id: UUID | None


@dataclass(frozen=True, slots=True)
class ComplaintPriorityLevelAssigned:
    """The complaint's priority level was set (FR-13, FR-14), by the AI result, the fallback or a person."""

    complaint_id: UUID
    priority_level_id: UUID
    priority_assignment_state: PriorityAssignmentState
    assigned_by_account_id: UUID | None


@dataclass(frozen=True, slots=True)
class ComplaintAnalysisRequested:
    """A complaint was submitted; `complaint_created` is published to the AI Microservice after the commit.

    The snapshot is built inside the submission transaction, so it shows the
    tenant's departments, priority levels and settings at that moment (ADR-009).
    """

    complaint_created: ComplaintCreated


@dataclass(frozen=True, slots=True)
class MonthlyComplaintLimitReached:
    """The complaint just accepted brought the tenant to its plan's monthly limit (D11, R3; step 7b).

    Raised once a month: the tenant admins are emailed that new complaints are refused until the next month.
    """

    month_starts_on: date  # the first day of the month, in the tenant's time zone
    maximum: int


@dataclass(frozen=True, slots=True)
class ComplaintAttachmentAdded:
    """A party of the complaint attached a file (FR-30); the audit log records it."""

    complaint_id: UUID
    complaint_attachment_id: UUID
    file_name: str
    size_in_bytes: int
    added_by_account_id: UUID


@dataclass(frozen=True, slots=True)
class ComplaintAttachmentRemoved:
    """Who attached a file removed it (FR-30). The audit log records it; its file is deleted after the commit."""

    complaint_id: UUID
    complaint_attachment_id: UUID
    file_name: str
    removed_by_account_id: UUID


@dataclass(frozen=True, slots=True)
class InternalCommentPosted:
    """A member of the staff wrote an internal comment on the complaint (FR-18); the customer never sees it."""

    complaint_id: UUID
    internal_comment_id: UUID
    written_by_account_id: UUID


@dataclass(frozen=True, slots=True)
class InternalCommentRevised:
    """Its author changed the comment within the change window (FR-18); the audit log keeps the text before."""

    complaint_id: UUID
    internal_comment_id: UUID
    revised_by_account_id: UUID
    previous_comment_text: str


@dataclass(frozen=True, slots=True)
class InternalCommentDeleted:
    """Its author deleted the comment within the change window (FR-18); the audit log keeps its text."""

    complaint_id: UUID
    internal_comment_id: UUID
    deleted_by_account_id: UUID
    previous_comment_text: str


@dataclass(frozen=True, slots=True)
class ComplaintDueDateSet:
    """The complaint's due date changed (FR-34): by a person, or from its priority level's days (no account)."""

    complaint_id: UUID
    due_date: date | None
    previous_due_date: date | None
    set_by_account_id: UUID | None


@dataclass(frozen=True, slots=True)
class ComplaintEscalatedToTenantAdmin:
    """The assigned employee escalated the complaint to the tenant admins (FR-39); its status does not change."""

    complaint_id: UUID
    complaint_escalation_id: UUID
    escalated_by_account_id: UUID
    escalation_reason: str
