"""The audit log on PostgreSQL (FR-23, TEST_POSTGRESQL_ADMIN_URL; skipped otherwise).

- No audit log interface can change or remove an entry.

Sprint 1 (account management): the tests that write an entry with a complaint's change (the change and its entry
in one transaction, the append-only trigger, the organization's entries in pages) return with the complaints'
processing and the audit log page (Sprints 5 and 6).
"""



from core_service.repositories.notifications_and_audit.audit_log_repository_protocols import (
    AuditLogEntryAppender,
    AuditLogEntryReader,
)


def _protocol_methods(protocol: type) -> set[str]:
    return {name for name, value in vars(protocol).items() if callable(value) and not name.startswith("_")}


def test_no_audit_log_interface_can_change_or_remove_an_entry() -> None:
    assert _protocol_methods(AuditLogEntryAppender) == {"append_audit_log_entry"}
    assert _protocol_methods(AuditLogEntryReader) == {
        "list_audit_log_entries_of_complaint", "list_organization_audit_log_entries",
    }
