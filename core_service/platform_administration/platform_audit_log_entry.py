"""One change a super admin made, as the platform log keeps it (step 7b), independent of any database driver.

`action_details` holds what the change was at that time (names, the values before and after, a
rejection's reason), so an entry still reads well after its tenant or plan was deleted.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class PlatformAction(StrEnum):
    PLATFORM_SET_UP = "platform_set_up"
    TENANT_CREATED = "tenant_created"
    TENANT_REGISTRATION_APPROVED = "tenant_registration_approved"
    TENANT_REGISTRATION_REJECTED = "tenant_registration_rejected"
    TENANT_SUSPENDED = "tenant_suspended"
    TENANT_REACTIVATED = "tenant_reactivated"
    TENANT_RENAMED = "tenant_renamed"
    TENANT_SUBSCRIPTION_PLAN_CHANGED = "tenant_subscription_plan_changed"
    SUBSCRIPTION_PLAN_DEFINED = "subscription_plan_defined"
    SUBSCRIPTION_PLAN_REVISED = "subscription_plan_revised"
    SUBSCRIPTION_PLAN_MADE_DEFAULT = "subscription_plan_made_default"
    SUBSCRIPTION_PLAN_DELETED = "subscription_plan_deleted"


@dataclass(frozen=True, slots=True)
class PlatformAuditLogEntry:
    platform_audit_log_entry_id: UUID
    platform_action: PlatformAction
    performed_by_super_admin_account_id: UUID
    performed_at: datetime
    performed_by_display_name: str | None = None
    tenant_id: UUID | None = None
    subscription_plan_id: UUID | None = None
    action_details: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class PlatformAuditLogPage:
    entries: list[PlatformAuditLogEntry]
    total_count: int
    page: int
    page_size: int
