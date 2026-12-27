"""In-memory implementation of the audit log interfaces (`audit_log_repository_protocols.py`). Append-only, like the table."""

from uuid import UUID

from core_service.notifications_and_audit.audit_log_entry import AuditLogAction, AuditLogEntry


class InMemoryAuditLogRepository:
    def __init__(self) -> None:
        self.entries: list[AuditLogEntry] = []

    def append_audit_log_entry(self, entry: AuditLogEntry) -> None:
        self.entries.append(entry)

    def list_audit_log_entries_of_complaint(self, complaint_id: UUID) -> list[AuditLogEntry]:
        return sorted((entry for entry in self.entries if entry.complaint_id == complaint_id), key=lambda entry: entry.performed_at)

    def list_organization_audit_log_entries(
        self, audit_log_action: AuditLogAction | None, first_row_index: int, page_size: int
    ) -> tuple[list[AuditLogEntry], int]:
        matching = sorted(
            (entry for entry in self.entries
             if entry.complaint_id is None and audit_log_action in (None, entry.audit_log_action)),
            key=lambda entry: entry.performed_at, reverse=True,
        )
        return matching[first_row_index:first_row_index + page_size], len(matching)
