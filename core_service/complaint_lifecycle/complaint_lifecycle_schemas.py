"""Request and response shapes (DTOs) of the complaint lifecycle: status transitions (ADR-015), comments, due dates,
escalations, ratings, manual department routing and priority assignment (FR-14) and similar complaints (FR-35).

The customer response is a separate type with fewer fields (ISP): the customer
never receives who changed the status or the internal reason, because those
fields do not exist in the type, not because a route forgot to hide them.

Sprint 4 (automatic analysis): the customer's status transitions (FR-37), manual department routing and priority
assignment (FR-14) and similar complaints (FR-35). The staff's transitions, the status, resolution and assignment
requests, comments, due dates, escalations and ratings return with Sprints 5 and 6.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_status_transition import ComplaintStatusTransition
from core_service.complaint_lifecycle.similar_complaint_lookup import SimilarComplaintsAnswer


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


class ComplaintDepartmentRoutingRequest(BaseModel):
    """The tenant admin routes the complaint to an active department by hand (FR-14)."""

    model_config = ConfigDict(extra="forbid")

    department_id: UUID


class ComplaintPriorityLevelAssignmentRequest(BaseModel):
    """The tenant admin, or an employee they delegated, sets the complaint's priority level by hand (FR-13, FR-14)."""

    model_config = ConfigDict(extra="forbid")

    priority_level_id: UUID


class SimilarComplaintResponse(BaseModel):
    complaint_id: UUID
    reference_number: str
    complaint_title: str
    status: ComplaintStatus
    similarity: float  # 0 to 1 (cosine similarity of the two embeddings)


class SimilarComplaintsResponse(BaseModel):
    is_embedding_available: bool  # false until the AI Microservice has sent this complaint's embedding
    similar_complaints: list[SimilarComplaintResponse]  # nearest first, at most 3, within the account's visibility


def similar_complaints_response_for(answer: SimilarComplaintsAnswer) -> SimilarComplaintsResponse:
    return SimilarComplaintsResponse(
        is_embedding_available=answer.is_embedding_available,
        similar_complaints=[
            SimilarComplaintResponse(
                complaint_id=item.complaint_id, reference_number=item.reference_number, complaint_title=item.complaint_title,
                status=item.status, similarity=round(max(0.0, min(1.0, item.similarity)), 4),
            )
            for item in answer.similar_complaints
        ],
    )
