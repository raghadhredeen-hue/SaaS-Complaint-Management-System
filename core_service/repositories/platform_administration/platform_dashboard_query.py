"""FR-03: the platform dashboard, for the super admin.

How many tenants are registered, how many are active, and how many complaints the active ones hold since they
began, with one row per active tenant (most complaints first). Only active tenants' databases are opened, and
there the complaints are counted, never read (CODE_ORGANIZATION_AND_NAMING: `platform_administration`).
"""

from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core_service.repositories.directory_db.tenant_directory_repository import TenantDirectoryReader
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus, TenantDirectoryEntry

ComplaintCounter = Callable[[TenantDirectoryEntry], int]  # one tenant's complaints, counted in its own database


@dataclass(frozen=True, slots=True)
class ActiveTenantComplaintCount:
    tenant_id: UUID
    tenant_slug: str
    display_name: str
    subscription_plan_id: UUID | None
    complaint_count: int


@dataclass(frozen=True, slots=True)
class PlatformDashboard:
    registered_tenant_count: int  # every tenant in the directory, pending and suspended included
    active_tenant_count: int
    complaint_count: int  # the active tenants' complaints since they began: the sum of `active_tenants`
    active_tenants: tuple[ActiveTenantComplaintCount, ...]


class PlatformDashboardQuery:
    def __init__(self, tenant_directory: TenantDirectoryReader, count_complaints_of: ComplaintCounter) -> None:
        self._tenant_directory = tenant_directory
        self._count_complaints_of = count_complaints_of

    def dashboard(self) -> PlatformDashboard:
        tenants = self._tenant_directory.list_tenants()
        active_tenants = sorted(
            (
                ActiveTenantComplaintCount(
                    entry.tenant_id, entry.tenant_slug, entry.display_name, entry.subscription_plan_id, self._count_complaints_of(entry)
                )
                for entry in tenants
                if entry.access_status is TenantAccessStatus.ACTIVE
            ),
            key=lambda row: (-row.complaint_count, row.display_name.casefold()),
        )
        return PlatformDashboard(
            registered_tenant_count=len(tenants),
            active_tenant_count=len(active_tenants),
            complaint_count=sum(row.complaint_count for row in active_tenants),
            active_tenants=tuple(active_tenants),
        )


def count_tenant_complaints(tenant_database_session: Session) -> int:
    """How many complaints one tenant database holds, whatever their status."""
    from core_service.repositories.complaint_lifecycle.complaint_tables import ComplaintRow

    return tenant_database_session.scalar(select(func.count()).select_from(ComplaintRow))
