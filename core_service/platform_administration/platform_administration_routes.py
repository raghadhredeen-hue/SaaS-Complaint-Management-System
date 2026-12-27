"""HTTP routes of platform administration (FR-01), under `/api/v1/platform`, and the public tenant registration.

- `GET` / `POST /platform/setup`: whether the platform still needs its first super admin, and creating
  them (once; 409 `platform_already_set_up` after). The new super admin is logged in at once.
- `/platform/tenants`: the super admin's tenants: the list, creating one (its database and its first
  tenant admin, who is emailed a link), and changing its registered name or access status.
- `POST /platform/tenants/{id}/registration-rejection`: rejecting a pending registration with a reason (step 7b);
  its database is dropped after the response, once the directory change is committed.
- `POST /tenant-registrations`: any organization registers itself and its tenant admin; it waits for
  the super admin's approval.
- `/platform/subscription-plans` (FR-02): the plans with how many tenants each has, defining, revising
  (`is_default: true` makes a plan the default) and deleting one.
- `GET /platform/dashboard` (FR-03): how many tenants are registered and active, and the active ones' complaints.
The super admin logs in with `POST /platform/auth/login` (`authentication_routes.py`).

Sprint 2 (platform administration and tenant setup): reading the platform log (`GET /platform/audit-log`) returns
with the logs (Sprint 6); its entries are still written.
"""

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Request, status

from core_service.authentication.authentication_dependencies import get_registration_limit
from core_service.authentication.registration_limit import RegistrationKind, RegistrationLimit, client_address_of
from core_service.authentication.super_admin_account import SuperAdminAccount
from core_service.platform_administration.platform_administration_dependencies import (
    get_authenticated_super_admin,
    get_platform_dashboard_query,
    get_platform_setup,
    get_subscription_plan_management,
    get_tenant_account_management,
)
from core_service.platform_administration.platform_administration_schemas import (
    PlatformDashboardResponse,
    PlatformLoginResponse,
    PlatformSetupRequest,
    PlatformSetupStatusResponse,
    SubscriptionPlanDefinitionRequest,
    SubscriptionPlanResponse,
    SubscriptionPlanRevisionRequest,
    TenantAccountResponse,
    TenantAccountRevisionRequest,
    TenantCreationRequest,
    TenantRegistrationRejectionRequest,
    TenantRegistrationRequest,
    TenantRegistrationResponse,
)
from core_service.platform_administration.platform_setup import PlatformSetup
from core_service.platform_administration.subscription_plan_management import SubscriptionPlanManagement
from core_service.platform_administration.tenant_account_management import TenantAccountManagement
from core_service.repositories.platform_administration.platform_dashboard_query import PlatformDashboardQuery

platform_administration_router = APIRouter()
_SETUP_TAG = "platform-setup"
_TENANTS_TAG = "platform-tenants"
_REGISTRATION_TAG = "tenant-registrations"
_PLANS_TAG = "subscription-plans"
_DASHBOARD_TAG = "platform-dashboard"


@platform_administration_router.get(
    "/platform/setup", tags=[_SETUP_TAG], operation_id="get_platform_setup_status", response_model=PlatformSetupStatusResponse
)
def get_platform_setup_status(platform_setup: PlatformSetup = Depends(get_platform_setup)) -> PlatformSetupStatusResponse:
    return PlatformSetupStatusResponse(is_open=platform_setup.is_open())


@platform_administration_router.post(
    "/platform/setup",
    tags=[_SETUP_TAG],
    operation_id="set_up_platform",
    status_code=status.HTTP_201_CREATED,
    response_model=PlatformLoginResponse,
)
def set_up_platform(
    request: PlatformSetupRequest, platform_setup: PlatformSetup = Depends(get_platform_setup)
) -> PlatformLoginResponse:
    """Creates the first super admin and logs them in (409 once the platform has one)."""
    result = platform_setup.set_up_platform(request.display_name, request.email, request.password)
    return PlatformLoginResponse.from_login_result(result)


@platform_administration_router.get(
    "/platform/tenants", tags=[_TENANTS_TAG], operation_id="list_tenant_accounts", response_model=list[TenantAccountResponse]
)
def list_tenant_accounts(
    _super_admin: SuperAdminAccount = Depends(get_authenticated_super_admin),
    management: TenantAccountManagement = Depends(get_tenant_account_management),
) -> list[TenantAccountResponse]:
    return [TenantAccountResponse.from_entry(entry) for entry in management.list_tenants()]


@platform_administration_router.post(
    "/platform/tenants",
    tags=[_TENANTS_TAG],
    operation_id="create_tenant_account",
    status_code=status.HTTP_201_CREATED,
    response_model=TenantAccountResponse,
)
def create_tenant_account(
    request: TenantCreationRequest,
    super_admin: SuperAdminAccount = Depends(get_authenticated_super_admin),
    management: TenantAccountManagement = Depends(get_tenant_account_management),
) -> TenantAccountResponse:
    """Creates an active tenant with its database; its tenant admin is emailed a link to set their password."""
    return TenantAccountResponse.from_entry(management.create_tenant(request.form(), super_admin.super_admin_account_id))


@platform_administration_router.patch(
    "/platform/tenants/{tenant_id}", tags=[_TENANTS_TAG], operation_id="revise_tenant_account", response_model=TenantAccountResponse
)
def revise_tenant_account(
    tenant_id: UUID,
    request: TenantAccountRevisionRequest,
    super_admin: SuperAdminAccount = Depends(get_authenticated_super_admin),
    management: TenantAccountManagement = Depends(get_tenant_account_management),
) -> TenantAccountResponse:
    """The registered name, and the access status: approve, suspend or reactivate (409 for any other change)."""
    return TenantAccountResponse.from_entry(
        management.revise_tenant(tenant_id, request.sent_changes(), super_admin.super_admin_account_id)
    )


@platform_administration_router.post(
    "/tenant-registrations",
    tags=[_REGISTRATION_TAG],
    operation_id="register_tenant",
    status_code=status.HTTP_201_CREATED,
    response_model=TenantRegistrationResponse,
)
def register_tenant(
    request: TenantRegistrationRequest,
    http_request: Request,
    management: TenantAccountManagement = Depends(get_tenant_account_management),
    registration_limit: RegistrationLimit = Depends(get_registration_limit),
) -> TenantRegistrationResponse:
    """Registers an organization and its tenant admin; nobody can use it before the super admin approves it.
    429 after 2 accepted registrations from one network address in an hour (`registration_limit.py`)."""
    client_address = client_address_of(http_request)
    registration_limit.ensure_allowed(client_address, RegistrationKind.TENANT)
    entry = management.register_tenant(request.registration_form())
    registration_limit.record(client_address, RegistrationKind.TENANT)
    return TenantRegistrationResponse(
        tenant_slug=entry.tenant_slug, display_name=entry.display_name, access_status=entry.access_status
    )


@platform_administration_router.get(
    "/platform/dashboard", tags=[_DASHBOARD_TAG], operation_id="get_platform_dashboard", response_model=PlatformDashboardResponse
)
def get_platform_dashboard(
    _super_admin: SuperAdminAccount = Depends(get_authenticated_super_admin),
    platform_dashboard_query: PlatformDashboardQuery = Depends(get_platform_dashboard_query),
) -> PlatformDashboardResponse:
    return PlatformDashboardResponse.from_dashboard(platform_dashboard_query.dashboard())


def _with_tenant_count(management: SubscriptionPlanManagement, subscription_plan_id: UUID) -> SubscriptionPlanResponse:
    return next(
        SubscriptionPlanResponse.from_plan(entry) for entry in management.list_plans()
        if entry.plan.subscription_plan_id == subscription_plan_id
    )


@platform_administration_router.get(
    "/platform/subscription-plans", tags=[_PLANS_TAG], operation_id="list_subscription_plans",
    response_model=list[SubscriptionPlanResponse],
)
def list_subscription_plans(
    _super_admin: SuperAdminAccount = Depends(get_authenticated_super_admin),
    management: SubscriptionPlanManagement = Depends(get_subscription_plan_management),
) -> list[SubscriptionPlanResponse]:
    return [SubscriptionPlanResponse.from_plan(entry) for entry in management.list_plans()]


@platform_administration_router.post(
    "/platform/subscription-plans", tags=[_PLANS_TAG], operation_id="define_subscription_plan",
    response_model=SubscriptionPlanResponse, status_code=status.HTTP_201_CREATED,
)
def define_subscription_plan(
    body: SubscriptionPlanDefinitionRequest,
    super_admin: SuperAdminAccount = Depends(get_authenticated_super_admin),
    management: SubscriptionPlanManagement = Depends(get_subscription_plan_management),
) -> SubscriptionPlanResponse:
    plan = management.define_plan(body.name_ar, body.name_en, body.limit(), super_admin.super_admin_account_id)
    return _with_tenant_count(management, plan.subscription_plan_id)


@platform_administration_router.patch(
    "/platform/subscription-plans/{subscription_plan_id}", tags=[_PLANS_TAG], operation_id="revise_subscription_plan",
    response_model=SubscriptionPlanResponse,
)
def revise_subscription_plan(
    subscription_plan_id: UUID,
    body: SubscriptionPlanRevisionRequest,
    super_admin: SuperAdminAccount = Depends(get_authenticated_super_admin),
    management: SubscriptionPlanManagement = Depends(get_subscription_plan_management),
) -> SubscriptionPlanResponse:
    changes = body.sent_changes()
    if changes or body.is_default is None:
        management.revise_plan(subscription_plan_id, changes, super_admin.super_admin_account_id)
    if body.is_default:
        management.make_default(subscription_plan_id, super_admin.super_admin_account_id)
    return _with_tenant_count(management, subscription_plan_id)


@platform_administration_router.delete(
    "/platform/subscription-plans/{subscription_plan_id}", tags=[_PLANS_TAG], operation_id="delete_subscription_plan",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_subscription_plan(
    subscription_plan_id: UUID,
    super_admin: SuperAdminAccount = Depends(get_authenticated_super_admin),
    management: SubscriptionPlanManagement = Depends(get_subscription_plan_management),
) -> None:
    management.delete_plan(subscription_plan_id, super_admin.super_admin_account_id)


@platform_administration_router.post(
    "/platform/tenants/{tenant_id}/registration-rejection", tags=[_TENANTS_TAG], operation_id="reject_tenant_registration",
    status_code=status.HTTP_204_NO_CONTENT,
)
def reject_tenant_registration(
    tenant_id: UUID,
    request: TenantRegistrationRejectionRequest,
    background_tasks: BackgroundTasks,
    super_admin: SuperAdminAccount = Depends(get_authenticated_super_admin),
    management: TenantAccountManagement = Depends(get_tenant_account_management),
) -> None:
    database_name = management.reject_tenant_registration(tenant_id, request.reason, super_admin.super_admin_account_id)
    # Background tasks run after the response, so after the request's directory transaction is committed.
    background_tasks.add_task(management.drop_rejected_tenant_database, database_name)
