"""`PermissionDelegation`: the tenant admin lets one employee of the tenant use one delegable permission.

Today the only delegable permission is setting a complaint's priority level by
hand (`DELEGABLE_PERMISSION_CODES`). The delegate uses it on the complaints
they can see (`complaint_visibility_scope.py`), like any other permission.
Revoking removes the row.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from core_service.authentication.permission_catalog import PermissionCode


@dataclass(frozen=True, slots=True)
class PermissionDelegation:
    permission_delegation_id: UUID
    delegate_account_id: UUID
    permission_code: PermissionCode
    granted_by_account_id: UUID
    granted_at: datetime
