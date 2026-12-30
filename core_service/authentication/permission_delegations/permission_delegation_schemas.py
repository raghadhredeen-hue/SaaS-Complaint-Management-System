"""Request and response shapes (DTOs) of permission delegations."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.permission_delegations.permission_delegation import PermissionDelegation


class PermissionDelegationGrantRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delegate_account_id: UUID
    permission_code: PermissionCode


class PermissionDelegationResponse(BaseModel):
    permission_delegation_id: UUID
    delegate_account_id: UUID
    permission_code: PermissionCode
    granted_by_account_id: UUID
    granted_at: datetime

    @classmethod
    def from_delegation(cls, delegation: PermissionDelegation) -> "PermissionDelegationResponse":
        return cls(
            permission_delegation_id=delegation.permission_delegation_id,
            delegate_account_id=delegation.delegate_account_id,
            permission_code=delegation.permission_code,
            granted_by_account_id=delegation.granted_by_account_id,
            granted_at=delegation.granted_at,
        )
