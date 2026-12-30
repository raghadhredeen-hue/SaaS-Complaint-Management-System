"""The only place where domain errors (and invalid request bodies) become HTTP responses.

Use cases raise `DomainRuleViolation` subclasses; routes never catch them. The
handler looks up the most specific class in `DOMAIN_ERROR_HTTP_RESPONSES` and
answers `{"error_code": ..., "details": {...}}`. Invalid bodies get the same
shape with `request_invalid`, so the frontend reads one format.

Sprint 5 (complaint handling): the errors of the account, platform, tenant setup, complaint submission and analysis
routes, and of handling a complaint (status, resolution, internal comments, due dates, escalation). The errors of
ratings, search filters and reports return with Sprint 6.
"""

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from core_service.authentication.authentication_domain_errors import (
    LoginTemporarilyLocked,
    RegistrationsLimitReached,
    AccountIsNotAnActiveTenantEmployee,
    AccountLacksPermission,
    AuthenticationRequired,
    CurrentPasswordIncorrect,
    DefaultRoleCannotBeDeleted,
    EmailAddressInvalid,
    EmailAlreadyRegistered,
    EmployeeAccountNotFound,
    EmployeeHasUnclosedAssignedComplaints,
    EmployeeDepartmentNotAssignable,
    EmployeeRoleNotAssignable,
    LoginPortalMismatch,
    LoginRefused,
    PasswordResetLinkInvalid,
    PasswordResetRequestsLimitReached,
    PermissionCodeNotDelegable,
    PermissionDelegationAlreadyGranted,
    PermissionDelegationNotFound,
    PhoneNumberInvalid,
    RoleHasEmployees,
    RoleNameTaken,
    RoleNotFound,
    RolePermissionCodeNotAssignable,
)
from core_service.complaint_api.api_error_codes import ApiErrorCode
from core_service.complaint_api.complaint_api_domain_errors import (
    ComplaintAttachmentLimitReached,
    ComplaintAttachmentNotFound,
    ComplaintAttachmentRemovalNotAllowed,
    ComplaintAttachmentTooLarge,
    ComplaintAttachmentTypeNotAllowed,
    ComplaintClosedForAttachments,
    ComplaintFormAnswersInvalid,
    ComplaintFormDefinitionInvalid,
    ComplaintFormVersionOutdated,
)
from core_service.complaint_lifecycle.complaint_domain_errors import (
    ComplaintClosedForEscalation,
    ComplaintDepartmentNotAssignable,
    ComplaintDueDateInPast,
    ComplaintEscalationNotAllowed,
    ComplaintNotFound,
    ComplaintPriorityLevelNotAssignable,
    ComplaintResolutionRequiredForResolvedStatus,
    ComplaintStatusTransitionNotAllowed,
    ComplaintStatusTransitionReasonMissing,
    InternalCommentChangeNotAllowed,
    InternalCommentChangeWindowClosed,
    InternalCommentNotFound,
)
from core_service.domain_rule_violation import DomainRuleViolation
from core_service.platform_administration.platform_administration_domain_errors import (
    PlatformAlreadySetUp,
    TenantAccessStatusChangeNotAllowed,
    TenantAccountNotFound,
    TenantProvisioningUnavailable,
    SubscriptionPlanNotFound,
    SubscriptionPlanNameTaken,
    SubscriptionPlanLimitInvalid,
    DefaultSubscriptionPlanCannotBeDeleted,
    SubscriptionPlanInUse,
    ActiveEmployeeAccountLimitReached,
    TenantMonthlyComplaintLimitReached,
    RejectionReasonInvalid,
)
from core_service.tenant_resolver.tenant_resolver_domain_errors import (
    TenantAccessRefused,
    TenantMismatch,
    TenantNotFound,
    TenantNotIdentified,
    TenantSlugInvalid,
    TenantSlugTaken,
)
from core_service.tenant_setup.tenant_setup_domain_errors import (
    TenantBrandColorInvalid,
    TenantBrandColorTooLight,
    TenantLogoNotFound,
    TenantLogoTooLarge,
    TenantLogoTypeNotAllowed,
    TenantTimeZoneUnknown,
    ComplaintTypeDepartmentNotAssignable,
    ComplaintTypeNameTaken,
    ComplaintTypeNotFound,
    ComplaintTypeNotSelectable,
    ComplaintTypePriorityLevelNotAssignable,
    DepartmentNameTaken,
    DepartmentNotFound,
    PriorityLevelNotFound,
    PriorityLevelSetInvalid,
)

DOMAIN_ERROR_HTTP_RESPONSES: dict[type[DomainRuleViolation], tuple[HTTPStatus, ApiErrorCode]] = {
    AuthenticationRequired: (HTTPStatus.UNAUTHORIZED, ApiErrorCode.AUTHENTICATION_REQUIRED),
    LoginRefused: (HTTPStatus.UNAUTHORIZED, ApiErrorCode.LOGIN_REFUSED),
    LoginPortalMismatch: (HTTPStatus.FORBIDDEN, ApiErrorCode.LOGIN_PORTAL_MISMATCH),
    LoginTemporarilyLocked: (HTTPStatus.TOO_MANY_REQUESTS, ApiErrorCode.LOGIN_TEMPORARILY_LOCKED),
    RegistrationsLimitReached: (HTTPStatus.TOO_MANY_REQUESTS, ApiErrorCode.REGISTRATIONS_LIMIT_REACHED),
    PasswordResetLinkInvalid: (HTTPStatus.BAD_REQUEST, ApiErrorCode.PASSWORD_RESET_LINK_INVALID),
    PasswordResetRequestsLimitReached: (HTTPStatus.TOO_MANY_REQUESTS, ApiErrorCode.PASSWORD_RESET_REQUESTS_LIMIT_REACHED),
    CurrentPasswordIncorrect: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.CURRENT_PASSWORD_INCORRECT),
    EmailAlreadyRegistered: (HTTPStatus.CONFLICT, ApiErrorCode.EMAIL_ALREADY_REGISTERED),
    EmailAddressInvalid: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.EMAIL_ADDRESS_INVALID),
    PhoneNumberInvalid: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.PHONE_NUMBER_INVALID),
    AccountLacksPermission: (HTTPStatus.FORBIDDEN, ApiErrorCode.ACCOUNT_LACKS_PERMISSION),
    TenantNotIdentified: (HTTPStatus.BAD_REQUEST, ApiErrorCode.TENANT_NOT_IDENTIFIED),
    TenantNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.TENANT_NOT_FOUND),
    TenantMismatch: (HTTPStatus.FORBIDDEN, ApiErrorCode.TENANT_MISMATCH),
    TenantAccessRefused: (HTTPStatus.FORBIDDEN, ApiErrorCode.TENANT_ACCESS_REFUSED),
    TenantSlugInvalid: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.TENANT_SLUG_INVALID),
    TenantSlugTaken: (HTTPStatus.CONFLICT, ApiErrorCode.TENANT_SLUG_TAKEN),
    PlatformAlreadySetUp: (HTTPStatus.CONFLICT, ApiErrorCode.PLATFORM_ALREADY_SET_UP),
    TenantAccountNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.TENANT_ACCOUNT_NOT_FOUND),
    TenantAccessStatusChangeNotAllowed: (HTTPStatus.CONFLICT, ApiErrorCode.TENANT_ACCESS_STATUS_CHANGE_NOT_ALLOWED),
    TenantProvisioningUnavailable: (HTTPStatus.SERVICE_UNAVAILABLE, ApiErrorCode.TENANT_PROVISIONING_UNAVAILABLE),
    SubscriptionPlanNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.SUBSCRIPTION_PLAN_NOT_FOUND),
    SubscriptionPlanNameTaken: (HTTPStatus.CONFLICT, ApiErrorCode.SUBSCRIPTION_PLAN_NAME_TAKEN),
    SubscriptionPlanLimitInvalid: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.SUBSCRIPTION_PLAN_LIMIT_INVALID),
    DefaultSubscriptionPlanCannotBeDeleted: (HTTPStatus.CONFLICT, ApiErrorCode.DEFAULT_SUBSCRIPTION_PLAN_CANNOT_BE_DELETED),
    SubscriptionPlanInUse: (HTTPStatus.CONFLICT, ApiErrorCode.SUBSCRIPTION_PLAN_IN_USE),
    ActiveEmployeeAccountLimitReached: (HTTPStatus.CONFLICT, ApiErrorCode.ACTIVE_EMPLOYEE_ACCOUNT_LIMIT_REACHED),
    TenantMonthlyComplaintLimitReached: (HTTPStatus.CONFLICT, ApiErrorCode.TENANT_MONTHLY_COMPLAINT_LIMIT_REACHED),
    TenantTimeZoneUnknown: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.TENANT_TIME_ZONE_UNKNOWN),
    TenantBrandColorInvalid: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.TENANT_BRAND_COLOR_INVALID),
    TenantBrandColorTooLight: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.TENANT_BRAND_COLOR_TOO_LIGHT),
    TenantLogoTooLarge: (HTTPStatus.REQUEST_ENTITY_TOO_LARGE, ApiErrorCode.TENANT_LOGO_TOO_LARGE),
    TenantLogoTypeNotAllowed: (HTTPStatus.UNSUPPORTED_MEDIA_TYPE, ApiErrorCode.TENANT_LOGO_TYPE_NOT_ALLOWED),
    TenantLogoNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.TENANT_LOGO_NOT_FOUND),
    RejectionReasonInvalid: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.REJECTION_REASON_INVALID),
    PriorityLevelNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.PRIORITY_LEVEL_NOT_FOUND),
    PriorityLevelSetInvalid: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.PRIORITY_LEVEL_SET_INVALID),
    DepartmentNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.DEPARTMENT_NOT_FOUND),
    DepartmentNameTaken: (HTTPStatus.CONFLICT, ApiErrorCode.DEPARTMENT_NAME_TAKEN),
    ComplaintTypeNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.COMPLAINT_TYPE_NOT_FOUND),
    ComplaintTypeNameTaken: (HTTPStatus.CONFLICT, ApiErrorCode.COMPLAINT_TYPE_NAME_TAKEN),
    ComplaintTypeDepartmentNotAssignable: (
        HTTPStatus.UNPROCESSABLE_ENTITY,
        ApiErrorCode.COMPLAINT_TYPE_DEPARTMENT_NOT_ASSIGNABLE,
    ),
    ComplaintTypePriorityLevelNotAssignable: (
        HTTPStatus.UNPROCESSABLE_ENTITY,
        ApiErrorCode.COMPLAINT_TYPE_PRIORITY_LEVEL_NOT_ASSIGNABLE,
    ),
    ComplaintTypeNotSelectable: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.COMPLAINT_TYPE_NOT_SELECTABLE),
    ComplaintNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.COMPLAINT_NOT_FOUND),
    ComplaintAttachmentNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.COMPLAINT_ATTACHMENT_NOT_FOUND),
    ComplaintAttachmentTypeNotAllowed: (
        HTTPStatus.UNSUPPORTED_MEDIA_TYPE, ApiErrorCode.COMPLAINT_ATTACHMENT_TYPE_NOT_ALLOWED
    ),
    ComplaintAttachmentTooLarge: (HTTPStatus.REQUEST_ENTITY_TOO_LARGE, ApiErrorCode.COMPLAINT_ATTACHMENT_TOO_LARGE),
    ComplaintAttachmentLimitReached: (HTTPStatus.CONFLICT, ApiErrorCode.COMPLAINT_ATTACHMENT_LIMIT_REACHED),
    ComplaintClosedForAttachments: (HTTPStatus.CONFLICT, ApiErrorCode.COMPLAINT_CLOSED_FOR_ATTACHMENTS),
    ComplaintAttachmentRemovalNotAllowed: (
        HTTPStatus.FORBIDDEN, ApiErrorCode.COMPLAINT_ATTACHMENT_REMOVAL_NOT_ALLOWED
    ),
    ComplaintFormDefinitionInvalid: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.COMPLAINT_FORM_DEFINITION_INVALID),
    ComplaintFormVersionOutdated: (HTTPStatus.CONFLICT, ApiErrorCode.COMPLAINT_FORM_VERSION_OUTDATED),
    ComplaintFormAnswersInvalid: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.COMPLAINT_FORM_ANSWERS_INVALID),
    ComplaintPriorityLevelNotAssignable: (
        HTTPStatus.UNPROCESSABLE_ENTITY,
        ApiErrorCode.COMPLAINT_PRIORITY_LEVEL_NOT_ASSIGNABLE,
    ),
    ComplaintDepartmentNotAssignable: (
        HTTPStatus.UNPROCESSABLE_ENTITY,
        ApiErrorCode.COMPLAINT_DEPARTMENT_NOT_ASSIGNABLE,
    ),
    AccountIsNotAnActiveTenantEmployee: (
        HTTPStatus.UNPROCESSABLE_ENTITY,
        ApiErrorCode.ACCOUNT_IS_NOT_AN_ACTIVE_TENANT_EMPLOYEE,
    ),
    PermissionCodeNotDelegable: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.PERMISSION_CODE_NOT_DELEGABLE),
    PermissionDelegationAlreadyGranted: (HTTPStatus.CONFLICT, ApiErrorCode.PERMISSION_DELEGATION_ALREADY_GRANTED),
    PermissionDelegationNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.PERMISSION_DELEGATION_NOT_FOUND),
    EmployeeAccountNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.EMPLOYEE_ACCOUNT_NOT_FOUND),
    EmployeeHasUnclosedAssignedComplaints: (HTTPStatus.CONFLICT, ApiErrorCode.EMPLOYEE_HAS_UNCLOSED_ASSIGNED_COMPLAINTS),
    EmployeeDepartmentNotAssignable: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.EMPLOYEE_DEPARTMENT_NOT_ASSIGNABLE),
    EmployeeRoleNotAssignable: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.EMPLOYEE_ROLE_NOT_ASSIGNABLE),
    RoleNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.ROLE_NOT_FOUND),
    RoleNameTaken: (HTTPStatus.CONFLICT, ApiErrorCode.ROLE_NAME_TAKEN),
    RolePermissionCodeNotAssignable: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.ROLE_PERMISSION_CODE_NOT_ASSIGNABLE),
    DefaultRoleCannotBeDeleted: (HTTPStatus.CONFLICT, ApiErrorCode.DEFAULT_ROLE_CANNOT_BE_DELETED),
    RoleHasEmployees: (HTTPStatus.CONFLICT, ApiErrorCode.ROLE_HAS_EMPLOYEES),
    ComplaintStatusTransitionNotAllowed: (HTTPStatus.CONFLICT, ApiErrorCode.COMPLAINT_STATUS_TRANSITION_NOT_ALLOWED),
    InternalCommentNotFound: (HTTPStatus.NOT_FOUND, ApiErrorCode.INTERNAL_COMMENT_NOT_FOUND),
    InternalCommentChangeNotAllowed: (HTTPStatus.FORBIDDEN, ApiErrorCode.INTERNAL_COMMENT_CHANGE_NOT_ALLOWED),
    InternalCommentChangeWindowClosed: (HTTPStatus.CONFLICT, ApiErrorCode.INTERNAL_COMMENT_CHANGE_WINDOW_CLOSED),
    ComplaintDueDateInPast: (HTTPStatus.UNPROCESSABLE_ENTITY, ApiErrorCode.COMPLAINT_DUE_DATE_IN_PAST),
    ComplaintEscalationNotAllowed: (HTTPStatus.FORBIDDEN, ApiErrorCode.COMPLAINT_ESCALATION_NOT_ALLOWED),
    ComplaintClosedForEscalation: (HTTPStatus.CONFLICT, ApiErrorCode.COMPLAINT_CLOSED_FOR_ESCALATION),
    ComplaintStatusTransitionReasonMissing: (
        HTTPStatus.UNPROCESSABLE_ENTITY,
        ApiErrorCode.COMPLAINT_STATUS_TRANSITION_REASON_MISSING,
    ),
    ComplaintResolutionRequiredForResolvedStatus: (
        HTTPStatus.CONFLICT,
        ApiErrorCode.COMPLAINT_RESOLUTION_REQUIRED_FOR_RESOLVED_STATUS,
    ),
}


def _http_response_for(error: DomainRuleViolation) -> tuple[HTTPStatus, str]:
    for error_class in type(error).__mro__:
        if error_class in DOMAIN_ERROR_HTTP_RESPONSES:
            http_status, api_error_code = DOMAIN_ERROR_HTTP_RESPONSES[error_class]
            return http_status, api_error_code.value
    return HTTPStatus.UNPROCESSABLE_ENTITY, "domain_rule_violation"


async def _respond_to_domain_rule_violation(_request: Request, error: DomainRuleViolation) -> JSONResponse:
    http_status, api_error_code = _http_response_for(error)
    return JSONResponse(
        status_code=http_status, content={"error_code": api_error_code, "details": dict(error.details)}
    )


async def _respond_to_invalid_request(_request: Request, error: RequestValidationError) -> JSONResponse:
    fields = [
        {"location": list(item["loc"]), "problem": item["type"], "message": item["msg"]} for item in error.errors()
    ]
    return JSONResponse(
        status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
        content=jsonable_encoder({"error_code": ApiErrorCode.REQUEST_INVALID.value, "details": {"fields": fields}}),
    )


def register_domain_error_responses(application: FastAPI) -> None:
    application.add_exception_handler(DomainRuleViolation, _respond_to_domain_rule_violation)
    application.add_exception_handler(RequestValidationError, _respond_to_invalid_request)
