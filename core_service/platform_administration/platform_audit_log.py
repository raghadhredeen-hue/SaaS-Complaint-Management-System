"""The platform log, seen from the use cases (step 7b): who among the super admins changed what, and when.

Every super admin change records one entry in the same directory transaction as the change itself, so a
change and its entry are saved or refused together. Logins are not recorded.
"""

from collections.abc import Mapping
from typing import Protocol
from uuid import UUID

from core_service.platform_administration.platform_audit_log_entry import PlatformAction, PlatformAuditLogPage


class PlatformAuditLogRecorder(Protocol):
    def record(
        self,
        platform_action: PlatformAction,
        performed_by_super_admin_account_id: UUID,
        *,
        tenant_id: UUID | None = None,
        subscription_plan_id: UUID | None = None,
        action_details: Mapping[str, object] | None = None,
    ) -> None: ...


class PlatformAuditLogReader(Protocol):
    def list_entries(self, platform_action: PlatformAction | None, page: int, page_size: int) -> PlatformAuditLogPage:
        """Newest first, each with the display name of the super admin who made it."""
        ...
