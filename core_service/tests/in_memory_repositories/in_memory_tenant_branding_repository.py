"""In-memory implementation of the organization's look reader and writer (FR-04)."""

from datetime import datetime
from uuid import UUID

from core_service.tenant_setup.tenant_branding import StoredTenantBranding, TenantBranding


class InMemoryTenantBrandingRepository:
    def __init__(self, branding: TenantBranding = TenantBranding()) -> None:
        self.stored = StoredTenantBranding(branding, None, None)
        self.lock_count = 0
        self.save_count = 0

    def get_tenant_branding(self) -> StoredTenantBranding:
        return self.stored

    def lock_tenant_branding(self) -> StoredTenantBranding:
        self.lock_count += 1
        return self.stored

    def save_tenant_branding(
        self, branding: TenantBranding, revised_at: datetime | None, revised_by_account_id: UUID | None
    ) -> None:
        self.save_count += 1
        self.stored = StoredTenantBranding(branding, revised_at, revised_by_account_id)
