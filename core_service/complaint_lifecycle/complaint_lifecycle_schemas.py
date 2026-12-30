"""Request and response shapes (DTOs) of the complaint lifecycle: status transitions (ADR-015), comments, due dates,
escalations, manual department routing and priority assignment (FR-14) and similar complaints (FR-35).

The customer response is a separate type with fewer fields (ISP): the customer
never receives who changed the status or the internal reason, because those
fields do not exist in the type, not because a route forgot to hide them.
"""

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_escalation import MAXIMUM_ESCALATION_REASON_LENGTH, ComplaintEscalation
from core_service.complaint_lifecycle.complaint_field_limits import MAXIMUM_RESOLUTION_SUMMARY_LENGTH
from core_service.complaint_lifecycle.complaint_status_transition import (
    MAXIMUM_TRANSITION_REASON_LENGTH,
    ComplaintStatusTransition,
)
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
from core_service.complaint_lifecycle.internal_comment import MAXIMUM_INTERNAL_COMMENT_LENGTH, InternalComment
from core_service.complaint_lifecycle.similar_complaint_lookup import SimilarComplaintsAnswer
from core_service.repositories.complaint_lifecycle.complaint_status_transition_listing_query import (
    VisibleComplaintStatusTransitions,
)


class ComplaintStatusTransitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_status: ComplaintStatus
    transition_reason: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=MAXIMUM_TRANSITION_REASON_LENGTH)] | None
    ) = None


class ComplaintAssignmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assigned_employee_account_id: UUID


class ComplaintResolutionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resolution_summary: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_RESOLUTION_SUMMARY_LENGTH)
    ]


class ComplaintStatusTransitionForStaffResponse(BaseModel):
    complaint_status_transition_id: UUID
    previous_status: ComplaintStatus | None
    new_status: ComplaintStatus
    changed_by_account_id: UUID
    changed_by_display_name: str | None
    changed_at: datetime
    transition_reason: str | None

    @classmethod
    def from_transition(
        cls, transition: ComplaintStatusTransition, changed_by_display_name: str | None = None
    ) -> "ComplaintStatusTransitionForStaffResponse":
        return cls(
            complaint_status_transition_id=transition.complaint_status_transition_id,
            previous_status=transition.previous_status,
            new_status=transition.new_status,
            changed_by_account_id=transition.changed_by_account_id,
            changed_by_display_name=changed_by_display_name,
            changed_at=transition.changed_at,
            transition_reason=transition.transition_reason,
        )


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
    visible_transitions: VisibleComplaintStatusTransitions,
) -> list[ComplaintStatusTransitionForStaffResponse] | list[ComplaintStatusTransitionForCustomerResponse]:
    if visible_transitions.viewer_is_customer:
        return [ComplaintStatusTransitionForCustomerResponse.from_transition(item) for item in visible_transitions.transitions]
    return [
        ComplaintStatusTransitionForStaffResponse.from_transition(
            item, visible_transitions.changed_by_display_names.get(item.changed_by_account_id)
        )
        for item in visible_transitions.transitions
    ]


class ComplaintStatusTransitionRuleResponse(BaseModel):
    previous_status: ComplaintStatus
    new_status: ComplaintStatus
    required_inputs: list[str]  # requirement codes, e.g. "transition_reason", "resolution_summary"


def transition_rule_responses(policy: ComplaintStatusTransitionPolicy) -> list[ComplaintStatusTransitionRuleResponse]:
    return [
        ComplaintStatusTransitionRuleResponse(
            previous_status=rule.previous_status,
            new_status=rule.new_status,
            required_inputs=[requirement.requirement_code for requirement in rule.requirements],
        )
        for rule in policy.transitions_open_to_staff()
    ]


# ---- FR-18: internal comments (staff only) ----------------------------------------------------------------

InternalCommentText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_INTERNAL_COMMENT_LENGTH)
]


class InternalCommentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    comment_text: InternalCommentText


class InternalCommentResponse(BaseModel):
    internal_comment_id: UUID
    comment_text: str
    written_by_account_id: UUID
    written_by_display_name: str
    written_at: datetime
    edited_at: datetime | None
    change_window_ends_at: datetime  # the author may change or delete it until then


def internal_comment_response_for(comment: InternalComment, names: dict[UUID, str]) -> InternalCommentResponse:
    return InternalCommentResponse(
        internal_comment_id=comment.internal_comment_id,
        comment_text=comment.comment_text,
        written_by_account_id=comment.written_by_account_id,
        written_by_display_name=names.get(comment.written_by_account_id, ""),
        written_at=comment.written_at,
        edited_at=comment.edited_at,
        change_window_ends_at=comment.change_window_ends_at(),
    )


# ---- FR-34: due date --------------------------------------------------------------------------------------

class ComplaintDueDateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    due_date: date | None  # null clears it; a person's date is never changed by the priority afterwards


# ---- FR-39: escalation ------------------------------------------------------------------------------------

class ComplaintEscalationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    escalation_reason: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_ESCALATION_REASON_LENGTH)
    ]


class ComplaintEscalationResponse(BaseModel):
    complaint_escalation_id: UUID
    escalated_by_account_id: UUID
    escalated_by_display_name: str
    escalation_reason: str
    escalated_at: datetime


def escalation_response_for(escalation: ComplaintEscalation, names: dict[UUID, str]) -> ComplaintEscalationResponse:
    return ComplaintEscalationResponse(
        complaint_escalation_id=escalation.complaint_escalation_id,
        escalated_by_account_id=escalation.escalated_by_account_id,
        escalated_by_display_name=names.get(escalation.escalated_by_account_id, ""),
        escalation_reason=escalation.escalation_reason,
        escalated_at=escalation.escalated_at,
    )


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
