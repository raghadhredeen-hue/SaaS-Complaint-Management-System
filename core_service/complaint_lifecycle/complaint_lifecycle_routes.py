"""HTTP routes of the complaint lifecycle: status transitions (ADR-015), resolution (FR-19), assignment (FR-17),
manual department routing and priority assignment (FR-14) and similar complaints (FR-35). No business rules here.

`POST /status-changes` and `POST /reopening` do not exist: every change,
including reopening, is `POST /status-transitions`. Each route names its own
tag, which becomes the service name in the generated frontend client.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, status

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import (
    get_authenticated_account,
    require_complaint_visible_to_account,
    require_customer_account,
    require_permission,
    require_tenant_staff_account,
)
from core_service.authentication.authentication_dependencies import get_account_display_name_reader
from core_service.authentication.permission_catalog import PermissionCode
from core_service.complaint_lifecycle.complaint_assignment import ComplaintAssignment
from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.complaint_lifecycle.complaint_due_date_management import ComplaintDueDateManagement
from core_service.complaint_lifecycle.complaint_escalation import ComplaintEscalationRecorder
from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
    get_complaint_assignment,
    get_complaint_department_routing,
    get_complaint_due_date_management,
    get_complaint_escalation_recorder,
    get_complaint_priority_assignment,
    get_complaint_resolution,
    get_complaint_status_transition_listing_query,
    get_complaint_status_transition_recorder,
    get_internal_comment_posting,
    get_similar_complaint_lookup,
)
from core_service.complaint_lifecycle.complaint_lifecycle_schemas import (
    ComplaintAssignmentRequest,
    ComplaintDepartmentRoutingRequest,
    ComplaintDueDateRequest,
    ComplaintEscalationRequest,
    ComplaintEscalationResponse,
    ComplaintPriorityLevelAssignmentRequest,
    ComplaintResolutionRequest,
    ComplaintStatusTransitionForCustomerResponse,
    ComplaintStatusTransitionForStaffResponse,
    ComplaintStatusTransitionRequest,
    ComplaintStatusTransitionRuleResponse,
    InternalCommentRequest,
    InternalCommentResponse,
    SimilarComplaintsResponse,
    escalation_response_for,
    internal_comment_response_for,
    similar_complaints_response_for,
    status_transition_responses_for,
    transition_rule_responses,
)
from core_service.complaint_lifecycle.complaint_priority_assignment import ComplaintPriorityAssignment
from core_service.complaint_lifecycle.complaint_resolution import ComplaintResolution
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
from core_service.complaint_lifecycle.internal_comment_posting import InternalCommentPosting
from core_service.complaint_lifecycle.similar_complaint_lookup import SimilarComplaintLookup
from core_service.repositories.authentication.user_account_repository_protocols import AccountDisplayNameReader
from core_service.repositories.complaint_lifecycle.complaint_status_transition_listing_query import (
    ComplaintStatusTransitionListingQuery,
)

complaint_lifecycle_router = APIRouter()

_STATUS_TRANSITIONS_TAG = "complaint-status-transitions"


@complaint_lifecycle_router.get(
    "/complaint-status-transition-rules",
    operation_id="list_complaint_status_transition_rules",
    tags=[_STATUS_TRANSITIONS_TAG],
    response_model=list[ComplaintStatusTransitionRuleResponse],
)
def list_complaint_status_transition_rules(
    _account: AuthenticatedAccount = Depends(require_tenant_staff_account),
) -> list[ComplaintStatusTransitionRuleResponse]:
    return transition_rule_responses(ComplaintStatusTransitionPolicy())


@complaint_lifecycle_router.get(
    "/complaints/{complaint_id}/status-transitions",
    operation_id="list_complaint_status_transitions",
    tags=[_STATUS_TRANSITIONS_TAG],
    response_model=list[ComplaintStatusTransitionForStaffResponse] | list[ComplaintStatusTransitionForCustomerResponse],
)
def list_complaint_status_transitions(
    complaint_id: UUID,
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    listing_query: ComplaintStatusTransitionListingQuery = Depends(get_complaint_status_transition_listing_query),
) -> list[ComplaintStatusTransitionForStaffResponse] | list[ComplaintStatusTransitionForCustomerResponse]:
    return status_transition_responses_for(listing_query.list_transitions_visible_to(account, complaint_id))


@complaint_lifecycle_router.post(
    "/complaints/{complaint_id}/status-transitions",
    operation_id="record_complaint_status_transition",
    tags=[_STATUS_TRANSITIONS_TAG],
    status_code=status.HTTP_201_CREATED,
    response_model=ComplaintStatusTransitionForStaffResponse,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def record_complaint_status_transition(
    complaint_id: UUID,
    request: ComplaintStatusTransitionRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD)),
    recorder: ComplaintStatusTransitionRecorder = Depends(get_complaint_status_transition_recorder),
) -> ComplaintStatusTransitionForStaffResponse:
    transition = recorder.record_transition(complaint_id, request.new_status, account.account_id, request.transition_reason)
    return ComplaintStatusTransitionForStaffResponse.from_transition(transition)


@complaint_lifecycle_router.post(
    "/complaints/{complaint_id}/resolution",
    operation_id="resolve_complaint",
    tags=["complaint-resolution"],
    status_code=status.HTTP_201_CREATED,
    response_model=ComplaintStatusTransitionForStaffResponse,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def resolve_complaint(
    complaint_id: UUID,
    request: ComplaintResolutionRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT)),
    complaint_resolution: ComplaintResolution = Depends(get_complaint_resolution),
) -> ComplaintStatusTransitionForStaffResponse:
    transition = complaint_resolution.resolve_complaint(complaint_id, request.resolution_summary, account.account_id)
    return ComplaintStatusTransitionForStaffResponse.from_transition(transition)


@complaint_lifecycle_router.put(
    "/complaints/{complaint_id}/assignment",
    operation_id="assign_complaint",
    tags=["complaint-assignment"],
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def assign_complaint(
    complaint_id: UUID,
    request: ComplaintAssignmentRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_ASSIGNMENT_MANAGE)),
    complaint_assignment: ComplaintAssignment = Depends(get_complaint_assignment),
) -> None:
    complaint_assignment.assign_complaint_to_employee(
        complaint_id, request.assigned_employee_account_id, account.account_id
    )


# ---- FR-18: internal comments. Staff of the complaint only; the customer never reaches them. ------------------

@complaint_lifecycle_router.get(
    "/complaints/{complaint_id}/internal-comments",
    operation_id="list_internal_comments",
    tags=["internal-comments"],
    response_model=list[InternalCommentResponse],
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def list_internal_comments(
    complaint_id: UUID,
    _account: AuthenticatedAccount = Depends(require_tenant_staff_account),
    posting: InternalCommentPosting = Depends(get_internal_comment_posting),
    display_names: AccountDisplayNameReader = Depends(get_account_display_name_reader),
) -> list[InternalCommentResponse]:
    comments = posting.list_internal_comments(complaint_id)
    names = display_names.display_names_of({comment.written_by_account_id for comment in comments})
    return [internal_comment_response_for(comment, names) for comment in comments]


@complaint_lifecycle_router.post(
    "/complaints/{complaint_id}/internal-comments",
    operation_id="post_internal_comment",
    tags=["internal-comments"],
    status_code=status.HTTP_201_CREATED,
    response_model=InternalCommentResponse,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def post_internal_comment(
    complaint_id: UUID,
    request: InternalCommentRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_INTERNAL_COMMENTS_WRITE)),
    posting: InternalCommentPosting = Depends(get_internal_comment_posting),
    display_names: AccountDisplayNameReader = Depends(get_account_display_name_reader),
) -> InternalCommentResponse:
    comment = posting.post_internal_comment(complaint_id, account.account_id, request.comment_text)
    return internal_comment_response_for(comment, display_names.display_names_of({account.account_id}))


@complaint_lifecycle_router.put(
    "/complaints/{complaint_id}/internal-comments/{internal_comment_id}",
    operation_id="revise_internal_comment",
    tags=["internal-comments"],
    response_model=InternalCommentResponse,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def revise_internal_comment(
    complaint_id: UUID,
    internal_comment_id: UUID,
    request: InternalCommentRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_INTERNAL_COMMENTS_WRITE)),
    posting: InternalCommentPosting = Depends(get_internal_comment_posting),
    display_names: AccountDisplayNameReader = Depends(get_account_display_name_reader),
) -> InternalCommentResponse:
    comment = posting.revise_internal_comment(complaint_id, internal_comment_id, account.account_id, request.comment_text)
    return internal_comment_response_for(comment, display_names.display_names_of({account.account_id}))


@complaint_lifecycle_router.delete(
    "/complaints/{complaint_id}/internal-comments/{internal_comment_id}",
    operation_id="delete_internal_comment",
    tags=["internal-comments"],
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def delete_internal_comment(
    complaint_id: UUID,
    internal_comment_id: UUID,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_INTERNAL_COMMENTS_WRITE)),
    posting: InternalCommentPosting = Depends(get_internal_comment_posting),
) -> None:
    posting.delete_internal_comment(complaint_id, internal_comment_id, account.account_id)


# ---- FR-34: the due date -------------------------------------------------------------------------------------

@complaint_lifecycle_router.put(
    "/complaints/{complaint_id}/due-date",
    operation_id="set_complaint_due_date",
    tags=["complaint-due-date"],
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def set_complaint_due_date(
    complaint_id: UUID,
    request: ComplaintDueDateRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_DUE_DATE_SET)),
    due_date_management: ComplaintDueDateManagement = Depends(get_complaint_due_date_management),
) -> None:
    due_date_management.set_due_date(complaint_id, request.due_date, account.account_id)


# ---- FR-39: escalation to the tenant admins ------------------------------------------------------------------

@complaint_lifecycle_router.get(
    "/complaints/{complaint_id}/escalations",
    operation_id="list_complaint_escalations",
    tags=["complaint-escalations"],
    response_model=list[ComplaintEscalationResponse],
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def list_complaint_escalations(
    complaint_id: UUID,
    _account: AuthenticatedAccount = Depends(require_tenant_staff_account),
    recorder: ComplaintEscalationRecorder = Depends(get_complaint_escalation_recorder),
    display_names: AccountDisplayNameReader = Depends(get_account_display_name_reader),
) -> list[ComplaintEscalationResponse]:
    escalations = recorder.list_complaint_escalations(complaint_id)
    names = display_names.display_names_of({escalation.escalated_by_account_id for escalation in escalations})
    return [escalation_response_for(escalation, names) for escalation in escalations]


@complaint_lifecycle_router.post(
    "/complaints/{complaint_id}/escalations",
    operation_id="escalate_complaint",
    tags=["complaint-escalations"],
    status_code=status.HTTP_201_CREATED,
    response_model=ComplaintEscalationResponse,
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def escalate_complaint(
    complaint_id: UUID,
    request: ComplaintEscalationRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_ESCALATIONS_RAISE)),
    recorder: ComplaintEscalationRecorder = Depends(get_complaint_escalation_recorder),
    display_names: AccountDisplayNameReader = Depends(get_account_display_name_reader),
) -> ComplaintEscalationResponse:
    escalation = recorder.escalate_to_tenant_admin(complaint_id, account.account_id, request.escalation_reason)
    return escalation_response_for(escalation, display_names.display_names_of({account.account_id}))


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
