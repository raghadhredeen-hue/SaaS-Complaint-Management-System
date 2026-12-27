"""The only reader and writer of `platform_audit_log_entries` (directory migration 0003, step 7b).

Each entry gets its own clock time (not the transaction's start), so the entries of one request keep
the order they were made in. `action_details` is stored as JSON: identifiers become text.
"""

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core_service.platform_administration.platform_audit_log_entry import (
    PlatformAction,
    PlatformAuditLogEntry,
    PlatformAuditLogPage,
)
from core_service.repositories.directory_db.directory_database_tables import (
    PlatformAuditLogEntryRow,
    SuperAdminAccountRow,
)


class SqlAlchemyPlatformAuditLogRepository:
    def __init__(self, directory_database_session: Session) -> None:
        self._session = directory_database_session

    def record(
        self,
        platform_action: PlatformAction,
        performed_by_super_admin_account_id: UUID,
        *,
        tenant_id: UUID | None = None,
        subscription_plan_id: UUID | None = None,
        action_details: Mapping[str, object] | None = None,
    ) -> None:
        self._session.add(
            PlatformAuditLogEntryRow(
                platform_audit_log_entry_id=uuid4(),
                platform_action=platform_action,
                performed_by_super_admin_account_id=performed_by_super_admin_account_id,
                performed_at=datetime.now(UTC),
                tenant_id=tenant_id,
                subscription_plan_id=subscription_plan_id,
                action_details=json.loads(json.dumps(dict(action_details or {}), default=str)),
            )
        )
        self._session.flush()

    def list_entries(self, platform_action: PlatformAction | None, page: int, page_size: int) -> PlatformAuditLogPage:
        condition = (
            PlatformAuditLogEntryRow.platform_action == platform_action if platform_action is not None else True
        )
        total_count = self._session.scalar(select(func.count()).select_from(PlatformAuditLogEntryRow).where(condition))
        rows = self._session.execute(
            select(PlatformAuditLogEntryRow, SuperAdminAccountRow.display_name)
            .outerjoin(
                SuperAdminAccountRow,
                SuperAdminAccountRow.super_admin_account_id == PlatformAuditLogEntryRow.performed_by_super_admin_account_id,
            )
            .where(condition)
            .order_by(PlatformAuditLogEntryRow.performed_at.desc())
            .limit(page_size)
            .offset((page - 1) * page_size)
        ).all()
        return PlatformAuditLogPage(
            [
                PlatformAuditLogEntry(
                    row.platform_audit_log_entry_id, row.platform_action, row.performed_by_super_admin_account_id,
                    row.performed_at, display_name, row.tenant_id, row.subscription_plan_id, row.action_details,
                )
                for row, display_name in rows
            ],
            total_count or 0, page, page_size,
        )
