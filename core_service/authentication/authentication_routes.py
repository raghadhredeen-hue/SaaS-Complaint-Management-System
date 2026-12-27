"""HTTP routes of authentication (FR-25), password recovery (FR-27), customer self-registration (FR-38)
and the own profile (FR-26). The tenant comes from the subdomain or `X-Tenant-Slug`. The super admin
logs in on the platform instead (`POST /platform/auth/login`, FR-01), and gets a platform token.

`GET /me` lets the frontend restore a session from a stored token: it answers 401 once the token
has expired or the account has been deactivated. `PATCH /me` and `PUT /me/password` change the
authenticated account itself, whatever its type.
"""

from fastapi import APIRouter, Depends, Request, Response, status

from core_service.authentication.account_permission_codes import AccountPermissionCodes
from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import get_authenticated_account
from core_service.authentication.authentication_dependencies import (
    get_account_permission_codes,
    get_active_user_account_reader,
    get_customer_registration,
    get_own_profile_editor,
    get_password_change,
    get_password_reset,
    get_registration_limit,
    get_user_account_login,
)
from core_service.authentication.authentication_schemas import (
    AccessTokenResponse,
    AuthenticatedAccountResponse,
    CustomerRegistrationRequest,
    LoginRequest,
    TenantLoginRequest,
    LoginResponse,
    NewPasswordRequest,
    OwnProfileRevisionRequest,
    PasswordChangeRequest,
    PasswordResetLinkAllowanceResponse,
    PasswordResetLinkRequest,
)
from core_service.authentication.password_change import PasswordChange
from core_service.authentication.password_reset import PasswordReset
from core_service.authentication.permission_catalog import permission_codes_for
from core_service.authentication.registration_limit import RegistrationKind, RegistrationLimit, client_address_of
from core_service.authentication.super_admin_login import SuperAdminLogin
from core_service.authentication.user_account_login import UserAccountLogin
from core_service.authentication.user_accounts.customer_registration import (
    CustomerRegistration,
    CustomerRegistrationForm,
)
from core_service.authentication.user_accounts.own_profile_editing import OwnProfileChanges, OwnProfileEditor
from core_service.platform_administration.platform_administration_dependencies import get_super_admin_login
from core_service.platform_administration.platform_administration_schemas import PlatformLoginResponse
from core_service.repositories.authentication.user_account_repository_protocols import ActiveUserAccountReader
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant

# No prefix: `/me` is the authenticated account (the one name in SOURCE_CODE_LAYOUT 7.1), not an `/auth` action.
authentication_router = APIRouter(tags=["authentication"])


@authentication_router.post("/auth/login", operation_id="log_in", response_model=LoginResponse)
def log_in(
    request: TenantLoginRequest,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    user_account_login: UserAccountLogin = Depends(get_user_account_login),
    account_permission_codes: AccountPermissionCodes = Depends(get_account_permission_codes),
) -> LoginResponse:
    login_result = user_account_login.log_in(request.email, request.password, tenant.tenant_id, request.login_portal)
    return LoginResponse.from_login_result(login_result, account_permission_codes.of(login_result.user_account))


@authentication_router.post("/platform/auth/login", operation_id="log_in_super_admin", response_model=PlatformLoginResponse)
def log_in_super_admin(
    request: LoginRequest, super_admin_login: SuperAdminLogin = Depends(get_super_admin_login)
) -> PlatformLoginResponse:
    """The super admin's login (FR-01): a platform token, accepted by the `/platform` routes only."""
    return PlatformLoginResponse.from_login_result(super_admin_login.log_in(request.email, request.password))


@authentication_router.get("/me", operation_id="get_authenticated_account", response_model=AuthenticatedAccountResponse)
def respond_with_authenticated_account(
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    active_user_account_reader: ActiveUserAccountReader = Depends(get_active_user_account_reader),
) -> AuthenticatedAccountResponse:
    user_account = active_user_account_reader.find_active_user_account(account.account_id)
    return AuthenticatedAccountResponse.from_user_account(user_account, account.permission_codes)


@authentication_router.patch("/me", operation_id="revise_own_profile", response_model=AuthenticatedAccountResponse)
def revise_own_profile(
    request: OwnProfileRevisionRequest,
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    own_profile_editor: OwnProfileEditor = Depends(get_own_profile_editor),
) -> AuthenticatedAccountResponse:
    user_account = own_profile_editor.revise_own_profile(
        account.account_id,
        OwnProfileChanges(request.display_name, request.phone_number, request.preferred_language),
    )
    return AuthenticatedAccountResponse.from_user_account(user_account, account.permission_codes)


@authentication_router.put("/me/password", operation_id="change_own_password", response_model=AccessTokenResponse)
def change_own_password(
    request: PasswordChangeRequest,
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    password_change: PasswordChange = Depends(get_password_change),
) -> AccessTokenResponse:
    """The other devices are logged out; this one keeps working with the returned token."""
    access_token = password_change.change_password(
        account.account_id, request.current_password, request.new_password, tenant.tenant_id
    )
    return AccessTokenResponse(access_token=access_token)


@authentication_router.post(
    "/customer-registrations",
    operation_id="register_customer",
    status_code=status.HTTP_201_CREATED,
    response_model=LoginResponse,
)
def register_customer(
    request: CustomerRegistrationRequest,
    http_request: Request,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    customer_registration: CustomerRegistration = Depends(get_customer_registration),
    registration_limit: RegistrationLimit = Depends(get_registration_limit),
) -> LoginResponse:
    """Creates a customer account and logs it in; a welcome email goes to the address (409 if it is taken).
    429 after 5 accepted registrations from one network address in an hour (`registration_limit.py`)."""
    client_address = client_address_of(http_request)
    registration_limit.ensure_allowed(client_address, RegistrationKind.CUSTOMER)
    login_result = customer_registration.register_customer(
        CustomerRegistrationForm(
            display_name=request.display_name,
            email=request.email,
            password=request.password,
            preferred_language=request.preferred_language,
            phone_number=request.phone_number,
        ),
        tenant.tenant_id,
    )
    registration_limit.record(client_address, RegistrationKind.CUSTOMER)
    return LoginResponse.from_login_result(
        login_result, permission_codes_for(login_result.user_account.account_type, frozenset())
    )


@authentication_router.post(
    "/auth/password-reset-requests",
    operation_id="request_password_reset",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=PasswordResetLinkAllowanceResponse,
)
def request_password_reset(
    request: PasswordResetLinkRequest,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    password_reset: PasswordReset = Depends(get_password_reset),
) -> PasswordResetLinkAllowanceResponse:
    """202 with the next allowed time, or 429 when it is too soon; the same for any address, known or not.
    The link is emailed only if the address belongs to an active account."""
    allowance = password_reset.request_password_reset(request.email, tenant.tenant_id)
    return PasswordResetLinkAllowanceResponse.from_allowance(allowance)


@authentication_router.post("/auth/password-resets", operation_id="reset_password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(
    request: NewPasswordRequest,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    password_reset: PasswordReset = Depends(get_password_reset),
) -> Response:
    password_reset.reset_password(request.password_reset_token, request.new_password, tenant.tenant_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
