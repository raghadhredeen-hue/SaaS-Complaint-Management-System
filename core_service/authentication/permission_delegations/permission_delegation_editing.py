"""`PermissionDelegationEditor`: the tenant admin grants or revokes a delegated permission.

Rules, each checked here and nowhere else:
- only a code in `DELEGABLE_PERMISSION_CODES` can be delegated (tenant-admin-only codes never can);
- only to an active employee of this tenant (`ActiveTenantEmployeeCheck`);
- one delegation per employee and code.
"""

from collections.abc import Callable
from datetime import datetime
from uuid import UUID, uuid4

from core_service.authentication.authentication_domain_errors import (
    PermissionCodeNotDelegable,
    PermissionDelegationAlreadyGranted,
    PermissionDelegationNotFound,
)
from core_service.authentication.permission_catalog import DELEGABLE_PERMISSION_CODES, PermissionCode
from core_service.authentication.permission_delegations.permission_delegation import PermissionDelegation
from core_service.authentication.user_accounts.active_tenant_employee_check import ActiveTenantEmployeeCheck
from core_service.repositories.authentication.permission_delegation_repository_protocols import (
    PermissionDelegationReader,
    PermissionDelegationWriter,
)


class PermissionDelegationEditor:
    def __init__(
        self,
        permission_delegation_reader: PermissionDelegationReader,
        permission_delegation_writer: PermissionDelegationWriter,
        active_tenant_employee_check: ActiveTenantEmployeeCheck,
        current_time: Callable[[], datetime],
    ) -> None:
        self._reader = permission_delegation_reader
        self._writer = permission_delegation_writer
        self._active_tenant_employee_check = active_tenant_employee_check
        self._current_time = current_time

    def grant_delegated_permission(
        self, delegate_account_id: UUID, permission_code: PermissionCode, granted_by_account_id: UUID
    ) -> PermissionDelegation:
        if permission_code not in DELEGABLE_PERMISSION_CODES:
            raise PermissionCodeNotDelegable(permission_code)
        self._active_tenant_employee_check.ensure_active_tenant_employee(delegate_account_id)
        if any(
            existing.delegate_account_id == delegate_account_id and existing.permission_code is permission_code
            for existing in self._reader.list_permission_delegations()
        ):
            raise PermissionDelegationAlreadyGranted()
        delegation = PermissionDelegation(uuid4(), delegate_account_id, permission_code, granted_by_account_id, self._current_time())
        self._writer.add_permission_delegation(delegation)
        return delegation

    def revoke_delegated_permission(self, permission_delegation_id: UUID) -> None:
        if self._reader.find_permission_delegation(permission_delegation_id) is None:
            raise PermissionDelegationNotFound(permission_delegation_id)
        self._writer.remove_permission_delegation(permission_delegation_id)
