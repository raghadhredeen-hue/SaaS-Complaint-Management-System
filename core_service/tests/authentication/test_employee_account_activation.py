"""The tenant admin deactivates and reactivates an employee account (FR-06).

- Deactivation is refused while the employee has assigned complaints that are not closed (new, in progress,
  resolved); it removes the employee's delegations and is recorded in the audit log.
- Reactivation passes the plan's active-employee limit and keeps the password.
- Doing it twice changes nothing and records nothing the second time.
"""

from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import (
    EmployeeAccountNotFound,
    EmployeeHasUnclosedAssignedComplaints,
)
from core_service.authentication.authentication_domain_events import (
    EmployeeAccountDeactivated,
    EmployeeAccountReactivated,
)
from core_service.authentication.permission_catalog import PermissionCode
from core_service.authentication.permission_delegations.permission_delegation import PermissionDelegation
from core_service.authentication.user_accounts.employee_account_activation import EmployeeAccountActivation
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import (
    InMemoryComplaintRecordRepository,
)
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryPermissionDelegationRepository,
    InMemoryUserAccountRepository,
)

ADMIN_ID = uuid4()
EMPLOYEE = UserAccount(uuid4(), "laila@north.test", "ليلى حسن", AccountType.TENANT_EMPLOYEE, InterfaceLanguage.ARABIC, True)
ADMIN = UserAccount(ADMIN_ID, "admin@north.test", "مدير", AccountType.TENANT_ADMIN, InterfaceLanguage.ARABIC, True)


class Bench:
    def __init__(self, *, employee: UserAccount = EMPLOYEE, limit_enforcement=None, plan_limit=None) -> None:
        self.accounts = InMemoryUserAccountRepository([employee, ADMIN])
        self.complaints = InMemoryComplaintRecordRepository()
        self.delegations = InMemoryPermissionDelegationRepository()
        self.events: list[object] = []
        subscriptions = DomainEventSubscriptions()
        for event_type in (EmployeeAccountDeactivated, EmployeeAccountReactivated):
            subscriptions.subscribe_in_transaction(event_type, self.events.append)
        self.dispatcher = DomainEventDispatcher(subscriptions)
        options = {}
        if limit_enforcement is not None:
            options = {"subscription_limit_enforcement": limit_enforcement, "plan_limit": plan_limit}
        self.activation = EmployeeAccountActivation(
            self.accounts, self.complaints, self.delegations, self.dispatcher, **options
        )

    def assign(self, status: ComplaintStatus) -> None:
        complaint = self.complaints.add_complaint(status=status)
        self.complaints.assign_employee(complaint.complaint_id, EMPLOYEE.user_account_id)

    def delegate(self) -> None:
        self.delegations.add_permission_delegation(PermissionDelegation(
            uuid4(), EMPLOYEE.user_account_id, PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN, ADMIN_ID, datetime.now(UTC)))


def test_deactivating_saves_inactive_removes_delegations_and_dispatches_once() -> None:
    bench = Bench()
    bench.delegate()

    deactivated = bench.activation.deactivate_employee_account(EMPLOYEE.user_account_id, ADMIN_ID)

    assert deactivated.is_active is False
    assert bench.accounts.find_active_user_account(EMPLOYEE.user_account_id) is None
    assert bench.delegations.delegated_permission_codes_of(EMPLOYEE.user_account_id) == frozenset()
    assert bench.events == [EmployeeAccountDeactivated(
        EMPLOYEE.user_account_id, ADMIN_ID, (PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN.value,))]


def test_deactivation_is_refused_while_unclosed_complaints_are_assigned() -> None:
    bench = Bench()
    bench.assign(ComplaintStatus.IN_PROGRESS)
    bench.assign(ComplaintStatus.RESOLVED)
    bench.assign(ComplaintStatus.CLOSED)
    bench.delegate()

    with pytest.raises(EmployeeHasUnclosedAssignedComplaints) as refusal:
        bench.activation.deactivate_employee_account(EMPLOYEE.user_account_id, ADMIN_ID)

    assert refusal.value.details == {"employee_account_id": str(EMPLOYEE.user_account_id), "unclosed_assigned_complaint_count": 2}
    assert bench.accounts.find_active_user_account(EMPLOYEE.user_account_id) is not None
    assert bench.delegations.delegated_permission_codes_of(EMPLOYEE.user_account_id) != frozenset()
    assert bench.events == []


def test_an_employee_with_only_closed_complaints_can_be_deactivated() -> None:
    bench = Bench()
    bench.assign(ComplaintStatus.CLOSED)

    assert bench.activation.deactivate_employee_account(EMPLOYEE.user_account_id, ADMIN_ID).is_active is False


def test_deactivating_an_inactive_employee_changes_nothing() -> None:
    bench = Bench(employee=replace(EMPLOYEE, is_active=False))

    assert bench.activation.deactivate_employee_account(EMPLOYEE.user_account_id, ADMIN_ID).is_active is False
    assert bench.events == []


def test_reactivating_is_refused_when_the_plan_is_full() -> None:
    from core_service.platform_administration.platform_administration_domain_errors import ActiveEmployeeAccountLimitReached
    from core_service.subscription_limits.subscription_limit_enforcement import SubscriptionLimitEnforcement
    from core_service.subscription_limits.subscription_plan import SubscriptionPlanLimit
    from core_service.tests.subscription_limits.test_subscription_limit_enforcement import CountingCounter

    bench = Bench(
        employee=replace(EMPLOYEE, is_active=False),
        limit_enforcement=SubscriptionLimitEnforcement(CountingCounter(employees=3), lambda: "Asia/Damascus"),
        plan_limit=SubscriptionPlanLimit(3, None),
    )

    with pytest.raises(ActiveEmployeeAccountLimitReached):
        bench.activation.reactivate_employee_account(EMPLOYEE.user_account_id, ADMIN_ID)

    assert bench.accounts.find_active_user_account(EMPLOYEE.user_account_id) is None
    assert bench.events == []


def test_reactivating_saves_active_and_dispatches_once() -> None:
    bench = Bench(employee=replace(EMPLOYEE, is_active=False))

    reactivated = bench.activation.reactivate_employee_account(EMPLOYEE.user_account_id, ADMIN_ID)

    assert reactivated.is_active is True
    assert bench.accounts.find_active_user_account(EMPLOYEE.user_account_id) is not None
    assert bench.events == [EmployeeAccountReactivated(EMPLOYEE.user_account_id, ADMIN_ID)]


def test_reactivating_an_active_employee_changes_nothing() -> None:
    bench = Bench()

    assert bench.activation.reactivate_employee_account(EMPLOYEE.user_account_id, ADMIN_ID).is_active is True
    assert bench.events == []


@pytest.mark.parametrize("account_id", [ADMIN_ID, uuid4()], ids=["tenant_admin", "unknown"])
def test_a_tenant_admin_or_unknown_account_is_not_found(account_id) -> None:
    bench = Bench()

    with pytest.raises(EmployeeAccountNotFound):
        bench.activation.deactivate_employee_account(account_id, ADMIN_ID)
    with pytest.raises(EmployeeAccountNotFound):
        bench.activation.reactivate_employee_account(account_id, ADMIN_ID)


def test_activation_events_are_recorded_in_the_audit_log() -> None:
    from core_service.notifications_and_audit.audit_log_entry import AuditLogAction
    from core_service.notifications_and_audit.audit_log_recording import AuditLogRecorder
    from core_service.tests.in_memory_repositories.in_memory_audit_log_repository import InMemoryAuditLogRepository

    audit_log = InMemoryAuditLogRepository()
    recorder = AuditLogRecorder(audit_log)

    recorder.record_employee_account_deactivation(EmployeeAccountDeactivated(
        EMPLOYEE.user_account_id, ADMIN_ID, (PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN.value,)))
    recorder.record_employee_account_reactivation(EmployeeAccountReactivated(EMPLOYEE.user_account_id, ADMIN_ID))

    assert [(entry.complaint_id, entry.audit_log_action, entry.performed_by_account_id, dict(entry.action_details))
            for entry in audit_log.entries] == [
        (None, AuditLogAction.EMPLOYEE_ACCOUNT_DEACTIVATED, ADMIN_ID,
         {"employee_account_id": str(EMPLOYEE.user_account_id),
          "removed_delegated_permission_codes": PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN.value}),
        (None, AuditLogAction.EMPLOYEE_ACCOUNT_REACTIVATED, ADMIN_ID, {"employee_account_id": str(EMPLOYEE.user_account_id)}),
    ]
