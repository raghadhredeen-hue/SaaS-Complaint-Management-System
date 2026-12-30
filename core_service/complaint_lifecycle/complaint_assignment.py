"""`ComplaintAssignment`: the tenant admin assigns a complaint to one employee of the tenant (FR-17, basic version).

The assigned employee is then the only employee who sees the complaint and acts
on it (`complaint_visibility_scope.py`). Assigning again replaces the employee.
Only an active employee of this tenant can be assigned (`ActiveTenantEmployeeCheck`).
It dispatches `ComplaintAssignedToEmployee`; the audit log reacts to it (ADR-007).
"""

from uuid import UUID

from core_service.authentication.user_accounts.active_tenant_employee_check import ActiveTenantEmployeeCheck
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintAssignedToEmployee
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintAssignmentWriter,
)


class ComplaintAssignment:
    def __init__(
        self,
        complaint_assignment_writer: ComplaintAssignmentWriter,
        active_tenant_employee_check: ActiveTenantEmployeeCheck,
        domain_event_dispatcher: DomainEventDispatcher,
    ) -> None:
        self._complaint_assignment_writer = complaint_assignment_writer
        self._active_tenant_employee_check = active_tenant_employee_check
        self._domain_event_dispatcher = domain_event_dispatcher

    def assign_complaint_to_employee(
        self, complaint_id: UUID, employee_account_id: UUID, assigned_by_account_id: UUID
    ) -> None:
        self._active_tenant_employee_check.ensure_active_tenant_employee(employee_account_id)
        self._complaint_assignment_writer.assign_employee(complaint_id, employee_account_id)
        self._domain_event_dispatcher.dispatch(
            ComplaintAssignedToEmployee(complaint_id, employee_account_id, assigned_by_account_id)
        )
