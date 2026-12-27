"""HTTP routes of the complaint lifecycle: status transitions (ADR-015), resolution (FR-19), assignment (FR-17),
manual department routing and priority assignment (FR-14) and similar complaints (FR-35). No business rules here.

`POST /status-changes` and `POST /reopening` do not exist: every change,
including reopening, is `POST /status-transitions`. Each route names its own
tag, which becomes the service name in the generated frontend client.

Sprint 3 (complaint submission): the customer reads the timeline of their complaint (FR-37). Recording a change,
the rules list, resolution, assignment, comments, due dates, escalations, ratings, routing, priority and similar
complaints return with their sprints (4 to 6).
"""

from uuid import UUID

from fastapi import APIRouter, Depends

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import require_customer_account
from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
    get_complaint_status_transition_listing_query,
)
from core_service.complaint_lifecycle.complaint_lifecycle_schemas import (
    ComplaintStatusTransitionForCustomerResponse,
    status_transition_responses_for,
)
from core_service.repositories.complaint_lifecycle.complaint_status_transition_listing_query import (
    ComplaintStatusTransitionListingQuery,
)

complaint_lifecycle_router = APIRouter()

_STATUS_TRANSITIONS_TAG = "complaint-status-transitions"


@complaint_lifecycle_router.get(
    "/complaints/{complaint_id}/status-transitions",
    operation_id="list_complaint_status_transitions",
    tags=[_STATUS_TRANSITIONS_TAG],
    response_model=list[ComplaintStatusTransitionForCustomerResponse],
)
def list_complaint_status_transitions(
    complaint_id: UUID,
    account: AuthenticatedAccount = Depends(require_customer_account),
    listing_query: ComplaintStatusTransitionListingQuery = Depends(get_complaint_status_transition_listing_query),
) -> list[ComplaintStatusTransitionForCustomerResponse]:
    return status_transition_responses_for(listing_query.list_transitions_visible_to(account, complaint_id))
