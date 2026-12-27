"""Interfaces on the organization's profile (FR-08). Reading and changing are separate (ISP)."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from core_service.tenant_setup.tenant_profile import StoredTenantProfile, TenantProfile


class TenantProfileReader(Protocol):
    def get_tenant_profile(self) -> StoredTenantProfile:
        """The migration creates the row, so it always exists."""
        ...


class TenantProfileWriter(Protocol):
    def lock_tenant_profile(self) -> StoredTenantProfile:
        """The current profile, with the row locked until the transaction ends (two admins saving at once)."""
        ...

    def save_tenant_profile(
        self, profile: TenantProfile, revised_at: datetime | None, revised_by_account_id: UUID | None
    ) -> None: ...
