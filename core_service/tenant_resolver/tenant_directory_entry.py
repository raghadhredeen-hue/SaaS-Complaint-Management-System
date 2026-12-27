"""One tenant as the directory database knows it (ADR-002), independent of any database driver.

A tenant is created either by the super admin (active at once, FR-01) or by its own tenant admin
through the public registration page; a self-registered tenant waits for the super admin's approval
(`pending_approval`), and nobody can use it until then (the Tenant Resolver refuses every status but
`active`).
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from core_service.subscription_limits.subscription_plan import NO_PLAN_LIMIT, SubscriptionPlanLimit


class TenantAccessStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    SUBSCRIPTION_EXPIRED = "subscription_expired"
    PENDING_APPROVAL = "pending_approval"  # directory migration 0002


class TenantRegistrationSource(StrEnum):
    """Who created the tenant (directory migration 0002)."""

    SUPER_ADMIN = "super_admin"
    SELF_REGISTRATION = "self_registration"


@dataclass(frozen=True, slots=True)
class TenantDirectoryEntry:
    tenant_id: UUID
    tenant_slug: str
    display_name: str  # the registered name; the name the tenant shows its users is in its own profile (FR-08)
    database_name: str
    access_status: TenantAccessStatus
    registration_source: TenantRegistrationSource = TenantRegistrationSource.SUPER_ADMIN
    registered_at: datetime | None = None  # set by the database
    subscription_plan_id: UUID | None = None  # None until registered: register_tenant gives the default plan
    subscription_plan_limit: SubscriptionPlanLimit = NO_PLAN_LIMIT  # the limits of that plan (FR-02, D11)
