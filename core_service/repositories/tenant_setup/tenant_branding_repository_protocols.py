"""Interfaces on the organization's look (FR-04). Reading and changing are separate (ISP)."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from core_service.tenant_setup.tenant_branding import StoredTenantBranding, TenantBranding


class TenantBrandingReader(Protocol):
    def get_tenant_branding(self) -> StoredTenantBranding:
        """The migration creates the row, so it always exists."""
        ...


class TenantBrandingWriter(Protocol):
    def lock_tenant_branding(self) -> StoredTenantBranding:
        """The current look, with the row locked until the transaction ends (two admins saving at once)."""
        ...

    def save_tenant_branding(
        self, branding: TenantBranding, revised_at: datetime | None, revised_by_account_id: UUID | None
    ) -> None: ...
