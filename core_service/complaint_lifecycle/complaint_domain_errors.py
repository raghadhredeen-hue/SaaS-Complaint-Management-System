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
