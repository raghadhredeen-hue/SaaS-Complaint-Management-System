"""HTTP routes of the complaint lifecycle: status transitions (ADR-015), resolution (FR-19), assignment (FR-17),
manual department routing and priority assignment (FR-14) and similar complaints (FR-35). No business rules here.

`POST /status-changes` and `POST /reopening` do not exist: every change,
including reopening, is `POST /status-transitions`. Each route names its own
tag, which becomes the service name in the generated frontend client.

Sprint 4 (automatic analysis): the customer reads the timeline of their complaint (FR-37); the staff route it by
hand, set its priority level (FR-14) and read its similar complaints (FR-35). Recording a change, the rules list,
the staff's timeline, resolution, assignment, comments, due dates, escalations and ratings return with Sprints 5
and 6.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, status

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import (
    require_complaint_visible_to_account,
    require_customer_account,
    require_permission,
    require_tenant_staff_account,
)
from core_service.authentication.permission_catalog import PermissionCode
from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
    get_complaint_department_routing,
    get_complaint_priority_assignment,
    get_complaint_status_transition_listing_query,
    get_similar_complaint_lookup,
)
from core_service.complaint_lifecycle.complaint_lifecycle_schemas import (
    ComplaintDepartmentRoutingRequest,
    ComplaintPriorityLevelAssignmentRequest,
    ComplaintStatusTransitionForCustomerResponse,
    SimilarComplaintsResponse,
    similar_complaints_response_for,
    status_transition_responses_for,
)
from core_service.complaint_lifecycle.complaint_priority_assignment import ComplaintPriorityAssignment
from core_service.complaint_lifecycle.similar_complaint_lookup import SimilarComplaintLookup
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


@complaint_lifecycle_router.put(
    "/complaints/{complaint_id}/department",
    operation_id="route_complaint_to_department",
    tags=["complaint-department-routing"],
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def route_complaint_to_department(
    complaint_id: UUID,
    request: ComplaintDepartmentRoutingRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_DEPARTMENT_ROUTE)),
    complaint_department_routing: ComplaintDepartmentRouting = Depends(get_complaint_department_routing),
) -> None:
    complaint_department_routing.route_manually(complaint_id, request.department_id, account.account_id)


@complaint_lifecycle_router.put(
    "/complaints/{complaint_id}/priority-level",
    operation_id="assign_complaint_priority_level",
    tags=["complaint-priority-assignment"],
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def assign_complaint_priority_level(
    complaint_id: UUID,
    request: ComplaintPriorityLevelAssignmentRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN)),
    complaint_priority_assignment: ComplaintPriorityAssignment = Depends(get_complaint_priority_assignment),
) -> None:
    complaint_priority_assignment.assign_manually(complaint_id, request.priority_level_id, account.account_id)


@complaint_lifecycle_router.get(
    "/complaints/{complaint_id}/similar-complaints",
    operation_id="list_similar_complaints",
    tags=["similar-complaints"],
    response_model=SimilarComplaintsResponse,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def list_similar_complaints(
    complaint_id: UUID,
    account: AuthenticatedAccount = Depends(require_tenant_staff_account),
    lookup: SimilarComplaintLookup = Depends(get_similar_complaint_lookup),
) -> SimilarComplaintsResponse:
    """FR-35: the staff only; the list keeps the account's visibility (ADR-018)."""
    return similar_complaints_response_for(lookup.similar_complaints_for(account, complaint_id))
