"""Small interfaces on `permission_delegations` (ISP, D15)."""

from typing import Protocol
from uuid import UUID

from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.permission_delegations.permission_delegation import PermissionDelegation


class DelegatedPermissionCodeReader(Protocol):
    """Read on every authenticated request, to add the delegated codes to the account's own."""

    def delegated_permission_codes_of(self, account_id: UUID) -> frozenset[PermissionCode]: ...


class PermissionDelegationReader(Protocol):
    def list_permission_delegations(self) -> list[PermissionDelegation]:
        """Oldest first."""
        ...

    def find_permission_delegation(self, permission_delegation_id: UUID) -> PermissionDelegation | None: ...


class PermissionDelegationWriter(Protocol):
    def add_permission_delegation(self, permission_delegation: PermissionDelegation) -> None: ...

    def remove_permission_delegation(self, permission_delegation_id: UUID) -> None: ...


class PermissionDelegationsOfAccountRemover(Protocol):
    def remove_permission_delegations_of(self, account_id: UUID) -> list[PermissionCode]:
        """Removes every delegation to this account (its deactivation, FR-06); returns their codes, sorted."""
        ...
