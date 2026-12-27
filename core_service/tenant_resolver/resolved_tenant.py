"""The tenant a request or a consumed message belongs to, once the Tenant Resolver has accepted it."""

from dataclasses import dataclass
from uuid import UUID

from core_service.subscription_limits.subscription_plan import NO_PLAN_LIMIT, SubscriptionPlanLimit


@dataclass(frozen=True, slots=True)
class ResolvedTenant:
    tenant_id: UUID
    tenant_slug: str
    database_name: str
    display_name: str  # the name the platform registered the tenant under (FR-01)
    # The limits of the tenant's plan, read with the tenant (FR-02, D11). The background processes keep
    # the default: limits are enforced where accounts and complaints are added, over HTTP.
    subscription_plan_limit: SubscriptionPlanLimit = NO_PLAN_LIMIT
