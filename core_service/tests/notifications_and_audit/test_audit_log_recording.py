"""Each audited domain event becomes one audit entry, written in the transaction of the change (FR-23).

Sprint 1 (account management): the employee accounts' entries only. The complaints' entries return with their
sprints (3 to 6).
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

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
