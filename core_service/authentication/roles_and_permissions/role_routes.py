"""HTTP routes of roles (FR-07), for the tenant admin only (`roles.manage`):
- the roles with their permissions and how many employees have each;
- the permissions a role may hold (the employee's own);
- defining, revising and deleting a role. Deleting the default role, or a role that employees
  still have, is refused (409).
"""

from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import require_permission
from core_service.authentication.authentication_dependencies import get_role_management, get_role_reader
from core_service.authentication.permission_catalog import EMPLOYEE_PERMISSION_CODES, PermissionCode
from core_service.authentication.roles_and_permissions.role import RoleWithEmployeeCount
from core_service.authentication.roles_and_permissions.role_management import RoleManagement
from core_service.authentication.roles_and_permissions.role_schemas import (
    RoleDefinitionRequest,
    RoleResponse,
    RoleRevisionRequest,
)
from core_service.repositories.authentication.role_repository_protocols import RoleReader

role_router = APIRouter(tags=["roles"])

_require_roles_manage = require_permission(PermissionCode.ROLES_MANAGE)


@role_router.get("/roles", operation_id="list_roles", response_model=list[RoleResponse])
def list_roles(
    _account: AuthenticatedAccount = Depends(_require_roles_manage),
    role_reader: RoleReader = Depends(get_role_reader),
) -> list[RoleResponse]:
    return [RoleResponse.from_role(item) for item in role_reader.list_roles_with_employee_counts()]


@role_router.get("/permission-codes", operation_id="list_permission_codes", response_model=list[PermissionCode])
def list_permission_codes(_account: AuthenticatedAccount = Depends(_require_roles_manage)) -> list[PermissionCode]:
    """The permissions a role may hold: the employee's own."""
    return sorted(EMPLOYEE_PERMISSION_CODES)


@role_router.post(
    "/roles", operation_id="define_role", status_code=status.HTTP_201_CREATED, response_model=RoleResponse
)
def define_role(
    request: RoleDefinitionRequest,
    _account: AuthenticatedAccount = Depends(_require_roles_manage),
    role_management: RoleManagement = Depends(get_role_management),
) -> RoleResponse:
    role = role_management.define_role(
        name_ar=request.name_ar, name_en=request.name_en, permission_codes=request.permission_codes
    )
    return RoleResponse.from_role(RoleWithEmployeeCount(role, 0))


@role_router.patch("/roles/{role_id}", operation_id="revise_role", response_model=RoleResponse)
def revise_role(
    role_id: UUID,
    request: RoleRevisionRequest,
    _account: AuthenticatedAccount = Depends(_require_roles_manage),
    role_management: RoleManagement = Depends(get_role_management),
    role_reader: RoleReader = Depends(get_role_reader),
) -> RoleResponse:
    role_management.revise_role(role_id, request.sent_changes())
    revised = next(item for item in role_reader.list_roles_with_employee_counts() if item.role.role_id == role_id)
    return RoleResponse.from_role(revised)


@role_router.delete("/roles/{role_id}", operation_id="delete_role", status_code=status.HTTP_204_NO_CONTENT)
def delete_role(
    role_id: UUID,
    _account: AuthenticatedAccount = Depends(_require_roles_manage),
    role_management: RoleManagement = Depends(get_role_management),
) -> Response:
    role_management.delete_role(role_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
