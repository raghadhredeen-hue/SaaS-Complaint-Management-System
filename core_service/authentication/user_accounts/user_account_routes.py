"""HTTP routes of employee accounts (FR-06), for the tenant admin only (`employee_accounts.manage`):
- the list of active employees, which the tenant admin manages and picks from when assigning a
  complaint (FR-17) or delegating a permission;
- creating an employee (a "set your password" link is emailed to them) and editing one;
- deactivating an employee (refused while a complaint that is not closed is assigned to them) and reactivating one.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, status

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import require_permission
from core_service.authentication.authentication_dependencies import (
    get_employee_account_activation,
    get_employee_account_management,
    get_employee_account_reader,
)
from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.user_accounts.employee_account_activation import EmployeeAccountActivation
from core_service.authentication.user_accounts.employee_account_management import EmployeeAccountManagement
from core_service.authentication.user_accounts.user_account_schemas import (
    EmployeeAccountCreationRequest,
    EmployeeAccountResponse,
    EmployeeAccountRevisionRequest,
)
from core_service.repositories.authentication.user_account_repository_protocols import EmployeeAccountReader
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant

user_account_router = APIRouter(tags=["employees"])


@user_account_router.get("/employees", operation_id="list_employee_accounts", response_model=list[EmployeeAccountResponse])
def list_employee_accounts(
    _account: AuthenticatedAccount = Depends(require_permission(PermissionCode.EMPLOYEE_ACCOUNTS_MANAGE)),
    employee_account_reader: EmployeeAccountReader = Depends(get_employee_account_reader),
    include_inactive: bool = False,
) -> list[EmployeeAccountResponse]:
    """The active employees (what the pickers list); with `include_inactive`, the deactivated ones too."""
    accounts = employee_account_reader.list_employee_accounts(include_inactive)
    return [EmployeeAccountResponse.from_user_account(account) for account in accounts]


@user_account_router.post(
    "/employees",
    operation_id="create_employee_account",
    status_code=status.HTTP_201_CREATED,
    response_model=EmployeeAccountResponse,
)
def create_employee_account(
    request: EmployeeAccountCreationRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.EMPLOYEE_ACCOUNTS_MANAGE)),
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    employee_account_management: EmployeeAccountManagement = Depends(get_employee_account_management),
) -> EmployeeAccountResponse:
    """Creates an active employee; a link to set their password is emailed to them (409 if the email is taken)."""
    created = employee_account_management.create_employee_account(request.form(), account.account_id, tenant.tenant_id)
    return EmployeeAccountResponse.from_user_account(created)


@user_account_router.patch(
    "/employees/{employee_account_id}",
    operation_id="revise_employee_account",
    response_model=EmployeeAccountResponse,
)
def revise_employee_account(
    employee_account_id: UUID,
    request: EmployeeAccountRevisionRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.EMPLOYEE_ACCOUNTS_MANAGE)),
    employee_account_management: EmployeeAccountManagement = Depends(get_employee_account_management),
) -> EmployeeAccountResponse:
    """Changes the name, the department or the language. The email cannot be changed."""
    revised = employee_account_management.revise_employee_account(
        employee_account_id, request.sent_changes(), account.account_id
    )
    return EmployeeAccountResponse.from_user_account(revised)


@user_account_router.post(
    "/employees/{employee_account_id}/deactivation",
    operation_id="deactivate_employee_account",
    response_model=EmployeeAccountResponse,
)
def deactivate_employee_account(
    employee_account_id: UUID,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.EMPLOYEE_ACCOUNTS_MANAGE)),
    employee_account_activation: EmployeeAccountActivation = Depends(get_employee_account_activation),
) -> EmployeeAccountResponse:
    """They can no longer log in and their open sessions end; their delegations are removed.
    409 `employee_has_unclosed_assigned_complaints` while a complaint that is not closed is assigned to them."""
    deactivated = employee_account_activation.deactivate_employee_account(employee_account_id, account.account_id)
    return EmployeeAccountResponse.from_user_account(deactivated)


@user_account_router.post(
    "/employees/{employee_account_id}/reactivation",
    operation_id="reactivate_employee_account",
    response_model=EmployeeAccountResponse,
)
def reactivate_employee_account(
    employee_account_id: UUID,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.EMPLOYEE_ACCOUNTS_MANAGE)),
    employee_account_activation: EmployeeAccountActivation = Depends(get_employee_account_activation),
) -> EmployeeAccountResponse:
    """They log in again with their old password (409 `active_employee_account_limit_reached` when the plan is full)."""
    reactivated = employee_account_activation.reactivate_employee_account(employee_account_id, account.account_id)
    return EmployeeAccountResponse.from_user_account(reactivated)
