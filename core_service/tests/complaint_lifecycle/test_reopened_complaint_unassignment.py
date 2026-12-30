"""A closed complaint reopened while its employee is inactive comes back unassigned (FR-06, FR-29).

Only CLOSED → IN_PROGRESS does it, and only when the assigned employee is inactive.

Sprint 5 (complaint handling): the unassignment and its event. Its audit entry (FR-23) returns with Sprint 6.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.authentication.account_type import AccountType
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
from core_service.complaint_lifecycle.complaint_domain_events import (
    ComplaintStatusTransitionRecorded,
    ComplaintUnassignedFromInactiveEmployee,
)
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.reopened_complaint_unassignment import (
    ReopenedComplaintUnassignment,
    subscribe_reopened_complaint_unassignment,
)
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import (
    InMemoryComplaintRecordRepository,
)
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryUserAccountRepository,
)

ADMIN_ID = uuid4()


def _employee(is_active: bool) -> UserAccount:
    return UserAccount(uuid4(), "laila@north.test", "ليلى", AccountType.TENANT_EMPLOYEE, InterfaceLanguage.ARABIC, is_active)


class Bench:
    def __init__(self, employee: UserAccount) -> None:
        self.employee = employee
        self.complaints = InMemoryComplaintRecordRepository()
        self.unassigned: list[ComplaintUnassignedFromInactiveEmployee] = []
        subscriptions = DomainEventSubscriptions()
        subscriptions.subscribe_in_transaction(ComplaintUnassignedFromInactiveEmployee, self.unassigned.append)
        self.dispatcher = DomainEventDispatcher(subscriptions)
        subscribe_reopened_complaint_unassignment(subscriptions, ReopenedComplaintUnassignment(
            self.complaints, InMemoryUserAccountRepository([employee]), self.complaints, self.dispatcher,
        ))
        self.complaint = self.complaints.add_complaint(status=ComplaintStatus.IN_PROGRESS)
        self.complaints.assign_employee(self.complaint.complaint_id, employee.user_account_id)

    def transition(self, previous: ComplaintStatus, new: ComplaintStatus) -> None:
        self.dispatcher.dispatch(ComplaintStatusTransitionRecorded(
            uuid4(), self.complaint.complaint_id, previous, new, ADMIN_ID, datetime.now(UTC)))

    def assignee(self):
        return self.complaints.find_complaint_visibility_facts(self.complaint.complaint_id).assigned_employee_account_id


def test_reopening_a_closed_complaint_of_an_inactive_employee_unassigns_it() -> None:
    bench = Bench(_employee(is_active=False))

    bench.transition(ComplaintStatus.CLOSED, ComplaintStatus.IN_PROGRESS)

    assert bench.assignee() is None
    assert bench.unassigned == [ComplaintUnassignedFromInactiveEmployee(
        bench.complaint.complaint_id, bench.employee.user_account_id, ADMIN_ID)]


def test_reopening_keeps_an_active_employee() -> None:
    bench = Bench(_employee(is_active=True))

    bench.transition(ComplaintStatus.CLOSED, ComplaintStatus.IN_PROGRESS)

    assert bench.assignee() == bench.employee.user_account_id
    assert bench.unassigned == []


@pytest.mark.parametrize(("previous", "new"), [
    (ComplaintStatus.RESOLVED, ComplaintStatus.IN_PROGRESS),
    (ComplaintStatus.NEW, ComplaintStatus.IN_PROGRESS),
    (ComplaintStatus.IN_PROGRESS, ComplaintStatus.RESOLVED),
    (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED),
    (None, ComplaintStatus.NEW),
], ids=["resolved_reopened", "started", "resolved", "closed", "registered"])
def test_other_transitions_change_no_assignment(previous, new) -> None:
    bench = Bench(_employee(is_active=False))

    bench.transition(previous, new)

    assert bench.assignee() == bench.employee.user_account_id
    assert bench.unassigned == []


def test_reopening_an_unassigned_complaint_changes_nothing() -> None:
    bench = Bench(_employee(is_active=False))
    bench.complaints.unassign_employee(bench.complaint.complaint_id)

    bench.transition(ComplaintStatus.CLOSED, ComplaintStatus.IN_PROGRESS)

    assert bench.unassigned == []
