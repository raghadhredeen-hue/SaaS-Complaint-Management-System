"""Each audited domain event becomes one audit entry, written in the transaction of the change (FR-23).

Sprint 4 (automatic analysis): the employee accounts', a complaint's files', department's and priority level's entries.
The assignment, comments, due dates, escalations and ratings return with their sprints (5 and 6).
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.complaint_lifecycle.complaint_domain_events import (
    ComplaintAttachmentAdded,
    ComplaintAttachmentRemoved,
    ComplaintPriorityLevelAssigned,
    ComplaintRoutedToDepartment,
)
from core_service.complaint_lifecycle.complaint_enums import DepartmentRoutingState, PriorityAssignmentState
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.notifications_and_audit.audit_log_entry import AuditLogAction
from core_service.notifications_and_audit.audit_log_recording import AuditLogRecorder, subscribe_audit_log_recording
from core_service.tests.in_memory_repositories.in_memory_audit_log_repository import InMemoryAuditLogRepository

NOW = datetime(2026, 11, 18, 9, 0, tzinfo=UTC)
COMPLAINT_ID, ADMIN_ID, EMPLOYEE_ID, DEPARTMENT_ID, LEVEL_ID, ROLE_ID = uuid4(), uuid4(), uuid4(), uuid4(), uuid4(), uuid4()


@pytest.fixture
def audit_log() -> InMemoryAuditLogRepository:
    return InMemoryAuditLogRepository()


@pytest.fixture
def dispatcher(audit_log) -> DomainEventDispatcher:
    subscriptions = DomainEventSubscriptions()
    subscribe_audit_log_recording(subscriptions, AuditLogRecorder(audit_log, current_time=lambda: NOW))
    return DomainEventDispatcher(subscriptions)


def test_a_change_made_by_the_system_has_no_account(dispatcher, audit_log) -> None:
    dispatcher.dispatch(ComplaintRoutedToDepartment(COMPLAINT_ID, None, DepartmentRoutingState.UNCLASSIFIED_NEEDS_REVIEW, None))
    dispatcher.dispatch(ComplaintPriorityLevelAssigned(COMPLAINT_ID, LEVEL_ID, PriorityAssignmentState.ASSIGNED_BY_AI, None))

    routed, prioritized = audit_log.entries
    assert (routed.audit_log_action, routed.performed_by_account_id) == (AuditLogAction.COMPLAINT_ROUTED_TO_DEPARTMENT, None)
    assert routed.action_details == {"department_id": None, "department_routing_state": "unclassified_needs_review"}
    assert (prioritized.audit_log_action, prioritized.performed_by_account_id) == (
        AuditLogAction.COMPLAINT_PRIORITY_LEVEL_ASSIGNED, None,
    )
    assert prioritized.action_details == {"priority_level_id": str(LEVEL_ID), "priority_assignment_state": "assigned_by_ai"}


def test_a_manual_routing_records_the_department_and_who_chose_it(dispatcher, audit_log) -> None:
    dispatcher.dispatch(ComplaintRoutedToDepartment(COMPLAINT_ID, DEPARTMENT_ID, DepartmentRoutingState.ROUTED_MANUALLY, ADMIN_ID))

    [entry] = audit_log.entries
    assert entry.performed_by_account_id == ADMIN_ID
    assert entry.action_details == {"department_id": str(DEPARTMENT_ID), "department_routing_state": "routed_manually"}


def test_a_new_employee_is_recorded_without_a_complaint_and_without_their_link(dispatcher, audit_log) -> None:
    from core_service.authentication.authentication_domain_events import EmployeeAccountCreated
    from core_service.authentication.user_accounts.user_account import InterfaceLanguage

    link = "https://north.example/password-reset/confirm?tenant=north&token=secret-one-time-token&welcome=1"
    dispatcher.dispatch(EmployeeAccountCreated(
        EMPLOYEE_ID, "sara@north.test", "سارة", DEPARTMENT_ID, ROLE_ID, InterfaceLanguage.ARABIC, ADMIN_ID, link, 72,
    ))

    [entry] = audit_log.entries
    assert (entry.complaint_id, entry.audit_log_action, entry.performed_by_account_id) == (
        None, AuditLogAction.EMPLOYEE_ACCOUNT_CREATED, ADMIN_ID
    )
    assert entry.action_details == {
        "employee_account_id": str(EMPLOYEE_ID), "email": "sara@north.test", "display_name": "سارة",
        "department_id": str(DEPARTMENT_ID), "role_id": str(ROLE_ID), "preferred_language": "ar",
    }
    assert "secret-one-time-token" not in str(entry)


def test_an_employee_edit_records_the_new_value_of_each_changed_field(dispatcher, audit_log) -> None:
    from core_service.authentication.authentication_domain_events import EmployeeAccountRevised

    dispatcher.dispatch(EmployeeAccountRevised(EMPLOYEE_ID, ADMIN_ID, {"department_id": str(DEPARTMENT_ID)}))

    [entry] = audit_log.entries
    assert (entry.complaint_id, entry.audit_log_action, entry.performed_by_account_id) == (
        None, AuditLogAction.EMPLOYEE_ACCOUNT_REVISED, ADMIN_ID
    )
    assert entry.action_details == {"employee_account_id": str(EMPLOYEE_ID), "department_id": str(DEPARTMENT_ID)}


def test_an_attached_file_and_its_removal_are_recorded_on_the_complaint(dispatcher, audit_log) -> None:
    attachment_id = uuid4()
    dispatcher.dispatch(ComplaintAttachmentAdded(COMPLAINT_ID, attachment_id, "إيصال.pdf", 2048, EMPLOYEE_ID))
    dispatcher.dispatch(ComplaintAttachmentRemoved(COMPLAINT_ID, attachment_id, "إيصال.pdf", EMPLOYEE_ID))

    added, removed = audit_log.entries
    assert (added.complaint_id, added.audit_log_action, added.performed_by_account_id) == (
        COMPLAINT_ID, AuditLogAction.COMPLAINT_ATTACHMENT_ADDED, EMPLOYEE_ID,
    )
    assert added.action_details == {
        "complaint_attachment_id": str(attachment_id), "file_name": "إيصال.pdf", "size_in_bytes": "2048",
    }
    assert (removed.audit_log_action, removed.performed_by_account_id) == (
        AuditLogAction.COMPLAINT_ATTACHMENT_REMOVED, EMPLOYEE_ID,
    )
    assert removed.action_details == {"complaint_attachment_id": str(attachment_id), "file_name": "إيصال.pdf"}

