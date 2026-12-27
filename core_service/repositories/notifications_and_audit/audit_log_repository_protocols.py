"""Interfaces on the audit log (FR-23).

Appending and reading are separate (ISP). Neither has an update or delete
method: audit entries can only be added.
"""

from typing import Protocol
from uuid import UUID

from core_service.notifications_and_audit.audit_log_entry import AuditLogAction, AuditLogEntry


class AuditLogEntryAppender(Protocol):
    def append_audit_log_entry(self, entry: AuditLogEntry) -> None: ...


class AuditLogEntryReader(Protocol):
    def list_audit_log_entries_of_complaint(self, complaint_id: UUID) -> list[AuditLogEntry]:
        """Oldest first."""
        ...

    def list_organization_audit_log_entries(
        self, audit_log_action: AuditLogAction | None, first_row_index: int, page_size: int
    ) -> tuple[list[AuditLogEntry], int]:
        """One page of the entries that name no complaint (`ORGANIZATION_AUDIT_LOG_ACTIONS`), newest first, and how
        many there are in all; `audit_log_action` narrows them to one action."""
        ...
