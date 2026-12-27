"""In-memory implementation of the organization's profile interfaces (`tenant_profile_repository_protocols.py`)."""

from datetime import datetime
from uuid import UUID

from core_service.tenant_setup.tenant_profile import StoredTenantProfile, TenantProfile


class InMemoryTenantProfileRepository:
    def __init__(self, profile: TenantProfile | None = None) -> None:
        self.stored = StoredTenantProfile(profile or TenantProfile(), revised_at=None, revised_by_account_id=None)
        self.save_count = 0
        self.lock_count = 0

    def get_tenant_profile(self) -> StoredTenantProfile:
        return self.stored

    def lock_tenant_profile(self) -> StoredTenantProfile:
        self.lock_count += 1
        return self.stored

    def save_tenant_profile(self, profile: TenantProfile, revised_at: datetime | None, revised_by_account_id: UUID | None) -> None:
        self.save_count += 1
        self.stored = StoredTenantProfile(profile, revised_at, revised_by_account_id)
