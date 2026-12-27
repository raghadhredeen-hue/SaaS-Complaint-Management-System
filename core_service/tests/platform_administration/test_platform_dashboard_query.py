"""FR-03: the platform dashboard counts the active tenants and their complaints, and never the others'."""

from uuid import uuid4

from core_service.repositories.platform_administration.platform_dashboard_query import PlatformDashboardQuery
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus, TenantDirectoryEntry
from core_service.tests.in_memory_repositories.in_memory_platform_repositories import InMemoryTenantDirectory


def tenant(slug: str, name: str, status: TenantAccessStatus = TenantAccessStatus.ACTIVE) -> TenantDirectoryEntry:
    return TenantDirectoryEntry(uuid4(), slug, name, f"tenant_{slug.replace('-', '_')}", status, subscription_plan_id=uuid4())


class CountingComplaints:
    """Complaint counts by tenant slug; remembers whose database was opened."""

    def __init__(self, counts: dict[str, int]) -> None:
        self.counts = counts
        self.opened: list[str] = []

    def __call__(self, entry: TenantDirectoryEntry) -> int:
        self.opened.append(entry.tenant_slug)
        return self.counts[entry.tenant_slug]


def test_counts_active_tenants_and_their_complaints_only() -> None:
    entries = [
        tenant("north-telecom", "North Telecom"),
        tenant("south-bank", "South Bank"),
        tenant("new-clinic", "عيادة جديدة", TenantAccessStatus.PENDING_APPROVAL),
        tenant("old-shop", "Old Shop", TenantAccessStatus.SUSPENDED),
    ]
    counter = CountingComplaints({"north-telecom": 9, "south-bank": 2, "new-clinic": 50, "old-shop": 70})

    dashboard = PlatformDashboardQuery(InMemoryTenantDirectory(entries), counter).dashboard()

    assert dashboard.registered_tenant_count == 4
    assert dashboard.active_tenant_count == 2
    assert dashboard.complaint_count == 11
    assert sorted(counter.opened) == ["north-telecom", "south-bank"]  # no other tenant's database is opened


def test_active_tenants_by_complaint_count_then_name() -> None:
    entries = [tenant("b-tenant", "Beta"), tenant("a-tenant", "alpha"), tenant("c-tenant", "Gamma")]
    counter = CountingComplaints({"b-tenant": 0, "a-tenant": 0, "c-tenant": 3})

    dashboard = PlatformDashboardQuery(InMemoryTenantDirectory(entries), counter).dashboard()

    assert [(row.display_name, row.complaint_count) for row in dashboard.active_tenants] == [("Gamma", 3), ("alpha", 0), ("Beta", 0)]
    first = dashboard.active_tenants[0]
    assert (first.tenant_slug, first.subscription_plan_id) == ("c-tenant", entries[2].subscription_plan_id)


def test_no_tenant_yet() -> None:
    dashboard = PlatformDashboardQuery(InMemoryTenantDirectory([]), CountingComplaints({})).dashboard()

    assert (dashboard.registered_tenant_count, dashboard.active_tenant_count, dashboard.complaint_count) == (0, 0, 0)
    assert dashboard.active_tenants == ()
