"""Request and response shapes (DTOs) of the complaint lifecycle: status transitions (ADR-015), comments, due dates,
escalations, ratings, manual department routing and priority assignment (FR-14) and similar complaints (FR-35).

The customer response is a separate type with fewer fields (ISP): the customer
never receives who changed the status or the internal reason, because those
fields do not exist in the type, not because a route forgot to hide them.

Sprint 3 (complaint submission): the customer's status transitions only (FR-37). The staff's response, the
requests, comments, due dates, escalations, ratings, routing, priority and similar complaints return with their
sprints (4 to 6).
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_status_transition import ComplaintStatusTransition


class ComplaintStatusTransitionForCustomerResponse(BaseModel):
    complaint_status_transition_id: UUID
    previous_status: ComplaintStatus | None
    new_status: ComplaintStatus
    changed_at: datetime

    @classmethod
    def from_transition(cls, transition: ComplaintStatusTransition) -> "ComplaintStatusTransitionForCustomerResponse":
        return cls(
            complaint_status_transition_id=transition.complaint_status_transition_id,
            previous_status=transition.previous_status,
            new_status=transition.new_status,
            changed_at=transition.changed_at,
        )


def status_transition_responses_for(
    transitions: list[ComplaintStatusTransition],
) -> list[ComplaintStatusTransitionForCustomerResponse]:
    return [ComplaintStatusTransitionForCustomerResponse.from_transition(item) for item in transitions]
