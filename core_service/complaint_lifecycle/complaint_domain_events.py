"""Domain events about a complaint. They never leave Core Service.

An account id that is None means the system made the change (the AI result or
the overdue analysis recovery), not a person.
"""

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID


from core_service.complaint_lifecycle.complaint_enums import (
    ComplaintStatus,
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
