"""HTTP routes of permission delegations: the tenant admin lets chosen employees set complaint priorities."""

from uuid import UUID

from fastapi import APIRouter, Depends, status

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import require_permission
from core_service.authentication.authentication_dependencies import (
    get_permission_delegation_editor,
    get_permission_delegation_reader,
)
from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.permission_delegations.permission_delegation_editing import (
    PermissionDelegationEditor,
)
from core_service.authentication.permission_delegations.permission_delegation_schemas import (
    PermissionDelegationGrantRequest,
    PermissionDelegationResponse,
)
from core_service.repositories.authentication.permission_delegation_repository_protocols import (
    PermissionDelegationReader,
)

permission_delegation_router = APIRouter(prefix="/permission-delegations", tags=["permission-delegations"])
_REQUIRE_DELEGATION_MANAGEMENT = Depends(require_permission(PermissionCode.PERMISSION_DELEGATIONS_MANAGE))


@permission_delegation_router.get(
    "", operation_id="list_permission_delegations", response_model=list[PermissionDelegationResponse]
)
def list_permission_delegations(
    _account: AuthenticatedAccount = _REQUIRE_DELEGATION_MANAGEMENT,
    permission_delegation_reader: PermissionDelegationReader = Depends(get_permission_delegation_reader),
) -> list[PermissionDelegationResponse]:
    return [
        PermissionDelegationResponse.from_delegation(delegation)
        for delegation in permission_delegation_reader.list_permission_delegations()
    ]


@permission_delegation_router.post(
    "",
    operation_id="grant_delegated_permission",
    status_code=status.HTTP_201_CREATED,
    response_model=PermissionDelegationResponse,
)
def grant_delegated_permission(
    request: PermissionDelegationGrantRequest,
    account: AuthenticatedAccount = _REQUIRE_DELEGATION_MANAGEMENT,
    permission_delegation_editor: PermissionDelegationEditor = Depends(get_permission_delegation_editor),
) -> PermissionDelegationResponse:
    return PermissionDelegationResponse.from_delegation(
        permission_delegation_editor.grant_delegated_permission(
            request.delegate_account_id, request.permission_code, account.account_id
        )
    )


@permission_delegation_router.delete(
    "/{permission_delegation_id}",
    operation_id="revoke_delegated_permission",
    status_code=status.HTTP_204_NO_CONTENT,
)
def revoke_delegated_permission(
    permission_delegation_id: UUID,
    _account: AuthenticatedAccount = _REQUIRE_DELEGATION_MANAGEMENT,
    permission_delegation_editor: PermissionDelegationEditor = Depends(get_permission_delegation_editor),
) -> None:
    permission_delegation_editor.revoke_delegated_permission(permission_delegation_id)
