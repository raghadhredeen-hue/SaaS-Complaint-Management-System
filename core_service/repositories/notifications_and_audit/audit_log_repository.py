"""`SqlAlchemyAuditLogRepository`: implements the appender and the reader of the audit log."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core_service.notifications_and_audit.audit_log_entry import AuditLogAction, AuditLogEntry
from core_service.repositories.notifications_and_audit.audit_log_tables import AuditLogEntryRow


class SqlAlchemyAuditLogRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def append_audit_log_entry(self, entry: AuditLogEntry) -> None:
        self._session.add(
            AuditLogEntryRow(
                audit_log_entry_id=entry.audit_log_entry_id,
                complaint_id=entry.complaint_id,
                audit_log_action=entry.audit_log_action,
                performed_by_account_id=entry.performed_by_account_id,
                performed_at=entry.performed_at,
                action_details=dict(entry.action_details),
            )
        )
        self._session.flush()

    def list_audit_log_entries_of_complaint(self, complaint_id: UUID) -> list[AuditLogEntry]:
        rows = self._session.scalars(
            select(AuditLogEntryRow)
            .where(AuditLogEntryRow.complaint_id == complaint_id)
            .order_by(AuditLogEntryRow.performed_at)
        ).all()
        return [_entry_of(row) for row in rows]

    def list_organization_audit_log_entries(
        self, audit_log_action: AuditLogAction | None, first_row_index: int, page_size: int
    ) -> tuple[list[AuditLogEntry], int]:
        conditions = [AuditLogEntryRow.complaint_id.is_(None)]
        if audit_log_action is not None:
            conditions.append(AuditLogEntryRow.audit_log_action == audit_log_action)
        total_count = self._session.scalar(select(func.count()).select_from(AuditLogEntryRow).where(*conditions))
        rows = self._session.scalars(
            select(AuditLogEntryRow)
            .where(*conditions)
            .order_by(AuditLogEntryRow.performed_at.desc(), AuditLogEntryRow.audit_log_entry_id)
            .offset(first_row_index)
            .limit(page_size)
        ).all()
        return [_entry_of(row) for row in rows], total_count


def _entry_of(row: AuditLogEntryRow) -> AuditLogEntry:
    return AuditLogEntry(
        audit_log_entry_id=row.audit_log_entry_id,
        complaint_id=row.complaint_id,
        audit_log_action=row.audit_log_action,
        performed_by_account_id=row.performed_by_account_id,
        performed_at=row.performed_at,
        action_details=row.action_details,
    )
