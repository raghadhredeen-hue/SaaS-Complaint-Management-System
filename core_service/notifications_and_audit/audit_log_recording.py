"""`AuditLogRecorder`: writes one audit entry for each audited domain event (FR-23, ADR-007).

It is subscribed **in the transaction** of the change, not after the commit:
the entry lives in the same tenant database as the complaint, so the change and
its entry are saved together or not at all. No outbox is needed here, because
nothing leaves the database (the outbox is for the emails, see
`notification_rules.py`). If the entry cannot be written, the change fails
with it: no change without its record.

The use cases never call it; they dispatch their events (SRP). A new audited
action is one more method here and one more line in `subscribe_audit_log_recording`.
The tenant admin's profile form (FR-08) and the employee accounts the tenant admin
creates and edits (FR-06) are audited the same way, with no complaint.

Sprint 4 (automatic analysis): the employee accounts, the organization's profile and its look, the files added to and
removed from a complaint (FR-30), and its department and priority level (FR-14). The other complaints' entries return
with their sprints (5 and 6).
"""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from core_service.authentication.authentication_domain_events import (
    EmployeeAccountCreated,
    EmployeeAccountDeactivated,
    EmployeeAccountReactivated,
    EmployeeAccountRevised,
)
from core_service.complaint_lifecycle.complaint_domain_events import (
    ComplaintAttachmentAdded,
    ComplaintAttachmentRemoved,
    ComplaintPriorityLevelAssigned,
    ComplaintRoutedToDepartment,
)
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventSubscriptions
from core_service.notifications_and_audit.audit_log_entry import AuditLogAction, AuditLogEntry
from core_service.repositories.notifications_and_audit.audit_log_repository_protocols import AuditLogEntryAppender
from core_service.tenant_setup.tenant_setup_domain_events import TenantBrandingRevised, TenantProfileRevised


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _text_of(value: UUID | None) -> str | None:
    return None if value is None else str(value)


class AuditLogRecorder:
    def __init__(
        self, audit_log_entry_appender: AuditLogEntryAppender, current_time: Callable[[], datetime] = _utc_now
    ) -> None:
        self._appender = audit_log_entry_appender
        self._current_time = current_time

    def record_department_routing(self, routed: ComplaintRoutedToDepartment) -> None:
        self._append(
            routed.complaint_id, AuditLogAction.COMPLAINT_ROUTED_TO_DEPARTMENT, routed.routed_by_account_id,
            {
                "department_id": _text_of(routed.department_id),
                "department_routing_state": routed.department_routing_state.value,
            },
        )

    def record_priority_level_assignment(self, assigned: ComplaintPriorityLevelAssigned) -> None:
        self._append(
            assigned.complaint_id, AuditLogAction.COMPLAINT_PRIORITY_LEVEL_ASSIGNED, assigned.assigned_by_account_id,
            {
                "priority_level_id": _text_of(assigned.priority_level_id),
                "priority_assignment_state": assigned.priority_assignment_state.value,
            },
        )

    def record_tenant_profile_revision(self, revised: TenantProfileRevised) -> None:
        """The details hold the new value of each changed field."""
        self._append(None, AuditLogAction.TENANT_PROFILE_REVISED, revised.revised_by_account_id, revised.changed_values())

    def record_tenant_branding_revision(self, revised: TenantBrandingRevised) -> None:
        """The details hold the new main colour and/or the new logo's id (None: back to the platform's)."""
        self._append(None, AuditLogAction.TENANT_BRANDING_REVISED, revised.revised_by_account_id, revised.changed_values)

    def record_employee_account_creation(self, created: EmployeeAccountCreated) -> None:
        """The details hold the new account's fields, never its "set your password" link."""
        self._append(None, AuditLogAction.EMPLOYEE_ACCOUNT_CREATED, created.created_by_account_id, created.audited_values())

    def record_employee_account_revision(self, revised: EmployeeAccountRevised) -> None:
        """The details hold the employee and the new value of each changed field."""
        self._append(None, AuditLogAction.EMPLOYEE_ACCOUNT_REVISED, revised.revised_by_account_id, revised.audited_values())

    def record_employee_account_deactivation(self, deactivated: EmployeeAccountDeactivated) -> None:
        """The details hold the employee and the codes of the delegations removed with it, if any."""
        self._append(
            None, AuditLogAction.EMPLOYEE_ACCOUNT_DEACTIVATED, deactivated.deactivated_by_account_id,
            deactivated.audited_values(),
        )

    def record_employee_account_reactivation(self, reactivated: EmployeeAccountReactivated) -> None:
        self._append(
            None, AuditLogAction.EMPLOYEE_ACCOUNT_REACTIVATED, reactivated.reactivated_by_account_id,
            reactivated.audited_values(),
        )

    def record_attachment_addition(self, added: ComplaintAttachmentAdded) -> None:
        self._append(
            added.complaint_id, AuditLogAction.COMPLAINT_ATTACHMENT_ADDED, added.added_by_account_id,
            {
                "complaint_attachment_id": str(added.complaint_attachment_id),
                "file_name": added.file_name,
                "size_in_bytes": str(added.size_in_bytes),
            },
        )

    def record_attachment_removal(self, removed: ComplaintAttachmentRemoved) -> None:
        self._append(
            removed.complaint_id, AuditLogAction.COMPLAINT_ATTACHMENT_REMOVED, removed.removed_by_account_id,
            {"complaint_attachment_id": str(removed.complaint_attachment_id), "file_name": removed.file_name},
        )

    def _append(
        self,
        complaint_id: UUID | None,
        audit_log_action: AuditLogAction,
        performed_by_account_id: UUID | None,
        action_details: dict[str, str | None],
    ) -> None:
        self._appender.append_audit_log_entry(
            AuditLogEntry(uuid4(), complaint_id, audit_log_action, performed_by_account_id, self._current_time(), action_details)
        )


def subscribe_audit_log_recording(subscriptions: DomainEventSubscriptions, recorder: AuditLogRecorder) -> None:
    subscriptions.subscribe_in_transaction(ComplaintRoutedToDepartment, recorder.record_department_routing)
    subscriptions.subscribe_in_transaction(ComplaintPriorityLevelAssigned, recorder.record_priority_level_assignment)
    subscriptions.subscribe_in_transaction(TenantProfileRevised, recorder.record_tenant_profile_revision)
    subscriptions.subscribe_in_transaction(TenantBrandingRevised, recorder.record_tenant_branding_revision)
    subscriptions.subscribe_in_transaction(EmployeeAccountCreated, recorder.record_employee_account_creation)
    subscriptions.subscribe_in_transaction(EmployeeAccountRevised, recorder.record_employee_account_revision)
    subscriptions.subscribe_in_transaction(EmployeeAccountDeactivated, recorder.record_employee_account_deactivation)
    subscriptions.subscribe_in_transaction(EmployeeAccountReactivated, recorder.record_employee_account_reactivation)
    subscriptions.subscribe_in_transaction(ComplaintAttachmentAdded, recorder.record_attachment_addition)
    subscriptions.subscribe_in_transaction(ComplaintAttachmentRemoved, recorder.record_attachment_removal)
