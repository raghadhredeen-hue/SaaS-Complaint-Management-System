"""The tenant admin deactivates and reactivates an employee account (FR-06).

An inactive employee cannot log in, and their open sessions stop at the next request, because every request
reads the account through `find_active_user_account`. Deactivation is refused while a complaint that is not
closed (new, in progress, resolved) is assigned to the employee, and it removes the employee's delegations.
Reactivation counts against the plan's active-employee limit (D11) and keeps the password.
Doing either twice changes nothing and records nothing the second time.
"""

from dataclasses import replace
from typing import TYPE_CHECKING
from uuid import UUID

from core_service.authentication.authentication_domain_errors import (
    EmployeeAccountNotFound,
    EmployeeHasUnclosedAssignedComplaints,
)
from core_service.authentication.authentication_domain_events import (
    EmployeeAccountDeactivated,
    EmployeeAccountReactivated,
)
from core_service.authentication.user_accounts.user_account import UserAccount
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.authentication.permission_delegation_repository_protocols import (
    PermissionDelegationsOfAccountRemover,
)
from core_service.repositories.authentication.user_account_repository_protocols import EmployeeAccountWriter
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    UnclosedAssignedComplaintCounter,
)
from core_service.subscription_limits.subscription_plan import NO_PLAN_LIMIT, SubscriptionPlanLimit

if TYPE_CHECKING:
    from core_service.subscription_limits.subscription_limit_enforcement import SubscriptionLimitEnforcement


class EmployeeAccountActivation:
    def __init__(
        self,
        employee_account_writer: EmployeeAccountWriter,
        unclosed_assigned_complaint_counter: UnclosedAssignedComplaintCounter,
        permission_delegations_remover: PermissionDelegationsOfAccountRemover,
        domain_event_dispatcher: DomainEventDispatcher,
        *,
        subscription_limit_enforcement: "SubscriptionLimitEnforcement | None" = None,
        plan_limit: SubscriptionPlanLimit = NO_PLAN_LIMIT,
    ) -> None:
        """The plan's active employee limit (D11) is enforced on reactivation when `subscription_limit_enforcement` is given."""
        self._employee_writer = employee_account_writer
        self._complaint_counter = unclosed_assigned_complaint_counter
        self._delegations_remover = permission_delegations_remover
        self._domain_event_dispatcher = domain_event_dispatcher
        self._subscription_limit_enforcement = subscription_limit_enforcement
        self._plan_limit = plan_limit

    def deactivate_employee_account(self, employee_account_id: UUID, deactivated_by_account_id: UUID) -> UserAccount:
        current = self._locked_employee(employee_account_id)
        if not current.is_active:
            return current
        unclosed_count = self._complaint_counter.count_unclosed_complaints_assigned_to(employee_account_id)
        if unclosed_count > 0:
            raise EmployeeHasUnclosedAssignedComplaints(employee_account_id, unclosed_count)
        self._employee_writer.save_employee_account_activity(employee_account_id, is_active=False)
        removed_codes = self._delegations_remover.remove_permission_delegations_of(employee_account_id)
        self._domain_event_dispatcher.dispatch(
            EmployeeAccountDeactivated(
                employee_account_id, deactivated_by_account_id, tuple(code.value for code in removed_codes)
            )
        )
        return replace(current, is_active=False)

    def reactivate_employee_account(self, employee_account_id: UUID, reactivated_by_account_id: UUID) -> UserAccount:
        current = self._locked_employee(employee_account_id)
        if current.is_active:
            return current
        if self._subscription_limit_enforcement is not None:
            from core_service.subscription_limits.subscription_limit_enforcement import PlanLimitKind

            self._subscription_limit_enforcement.ensure_tenant_within_plan_limit(
                self._plan_limit, PlanLimitKind.ACTIVE_EMPLOYEE_ACCOUNTS
            )
        self._employee_writer.save_employee_account_activity(employee_account_id, is_active=True)
        self._domain_event_dispatcher.dispatch(EmployeeAccountReactivated(employee_account_id, reactivated_by_account_id))
        return replace(current, is_active=True)

    def _locked_employee(self, employee_account_id: UUID) -> UserAccount:
        current = self._employee_writer.lock_employee_account(employee_account_id)
        if current is None:
            raise EmployeeAccountNotFound(employee_account_id)
        return current
