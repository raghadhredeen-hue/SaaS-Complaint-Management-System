"""Small interfaces on the `complaints` row, one per writer or reader (ISP, D15).

Each one sees only the columns it needs: the priority writer cannot change the
status, the status writer cannot change the priority, and the department
routing writer can change neither, and the assignment writer changes only
the assigned employee. `lock_*` methods take
a row lock until the transaction ends, so two writers of the same column on the
same complaint run one after the other.
"""

from collections.abc import Iterable
from typing import TYPE_CHECKING, Protocol
from uuid import UUID

from core_service.complaint_lifecycle.complaint_listing_criteria import ComplaintListingCriteria, ComplaintListingPage
from core_service.complaint_lifecycle.complaint_summary import (
    ComplaintFormAnswers,
    ComplaintSummary,
    NewComplaint,
)

if TYPE_CHECKING:
    from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityScope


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
