from datetime import date
from uuid import UUID

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.domain_rule_violation import DomainRuleViolation


class ComplaintNotFound(DomainRuleViolation):
    def __init__(self, complaint_id: UUID) -> None:
        super().__init__("No complaint with this id.", {"complaint_id": str(complaint_id)})


class ComplaintPriorityLevelNotAssignable(DomainRuleViolation):
    """A person chose a level that does not exist or is inactive (FR-14)."""

    def __init__(self, priority_level_id: UUID) -> None:
        super().__init__(
            "Only an active priority level of this tenant can be assigned.",
            {"priority_level_id": str(priority_level_id)},
        )


class ComplaintDepartmentNotAssignable(DomainRuleViolation):
    """A person chose a department that does not exist or is inactive (FR-14)."""

    def __init__(self, department_id: UUID) -> None:
        super().__init__(
            "Only an active department of this tenant can be chosen.", {"department_id": str(department_id)}
        )


def _transition_details(previous_status: ComplaintStatus | None, new_status: ComplaintStatus) -> dict[str, object]:
    return {"previous_status": previous_status.value if previous_status else None, "new_status": new_status.value}


class ComplaintStatusTransitionNotAllowed(DomainRuleViolation):
    """The pair (previous status, new status) is not in `ALLOWED_COMPLAINT_STATUS_TRANSITIONS` (ADR-015)."""

    def __init__(self, previous_status: ComplaintStatus | None, new_status: ComplaintStatus) -> None:
        super().__init__("This status transition is not allowed.", _transition_details(previous_status, new_status))


class ComplaintStatusTransitionReasonMissing(DomainRuleViolation):
    """Reopening and closing a new complaint need a reason."""

    def __init__(self, previous_status: ComplaintStatus | None, new_status: ComplaintStatus) -> None:
        super().__init__("This status transition needs a reason.", _transition_details(previous_status, new_status))


class ComplaintResolutionRequiredForResolvedStatus(DomainRuleViolation):
    """A complaint becomes `resolved` only through the resolution use case, with a resolution summary (FR-19)."""

    def __init__(self) -> None:
        super().__init__("A complaint is resolved only by documenting its resolution.")


class InternalCommentNotFound(DomainRuleViolation):
    def __init__(self, internal_comment_id: UUID) -> None:
        super().__init__("No internal comment with this id.", {"internal_comment_id": str(internal_comment_id)})


class InternalCommentChangeNotAllowed(DomainRuleViolation):
    """Only the author changes or deletes a comment."""

    def __init__(self, internal_comment_id: UUID) -> None:
        super().__init__("Only the author can change this comment.", {"internal_comment_id": str(internal_comment_id)})


class InternalCommentChangeWindowClosed(DomainRuleViolation):
    """A comment can be changed or deleted only in the minutes after it was written (FR-18)."""

    def __init__(self, internal_comment_id: UUID, window_minutes: int) -> None:
        super().__init__(
            "The comment can no longer be changed.",
            {"internal_comment_id": str(internal_comment_id), "window_minutes": str(window_minutes)},
        )


class ComplaintDueDateInPast(DomainRuleViolation):
    """A due date set by hand is today or later, in the tenant's calendar (FR-34)."""

    def __init__(self, due_date: date, tenant_today: date) -> None:
        super().__init__(
            "The due date is before today.", {"due_date": due_date.isoformat(), "tenant_today": tenant_today.isoformat()}
        )


class ComplaintEscalationNotAllowed(DomainRuleViolation):
    """Only the employee the complaint is assigned to escalates it (FR-39)."""

    def __init__(self, complaint_id: UUID) -> None:
        super().__init__("Only the assigned employee can escalate this complaint.", {"complaint_id": str(complaint_id)})


class ComplaintClosedForEscalation(DomainRuleViolation):
    def __init__(self, complaint_id: UUID) -> None:
        super().__init__("A closed complaint cannot be escalated.", {"complaint_id": str(complaint_id)})
