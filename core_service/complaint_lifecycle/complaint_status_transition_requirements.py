"""What a status transition may require before it is recorded (ADR-015).

Each requirement is one class (SRP). A new requirement, such as "an employee
must be assigned first", is a new class added to the rules table; the policy
and the recorder do not change (OCP). Every requirement either raises a domain
error or returns nothing (LSP).

`requirement_code` tells the frontend which input to ask for
(`GET /complaint-status-transition-rules`).
"""

from dataclasses import dataclass
from typing import Protocol

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus


@dataclass(frozen=True, slots=True)
class ProposedStatusTransition:
    previous_status: ComplaintStatus | None
    new_status: ComplaintStatus
    transition_reason: str | None = None
    resolution_summary: str | None = None


class StatusTransitionRequirement(Protocol):
    requirement_code: str

    def ensure_satisfied(self, proposed_transition: ProposedStatusTransition) -> None: ...
