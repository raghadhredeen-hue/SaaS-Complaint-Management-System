"""`ComplaintDepartmentRouting`: the only writer of a complaint's department (FR-12, FR-14).

Three paths set the department, and all of them go through here:
- the AI result (`ai_analysis_result_application.py`);
- no result in time (`overdue_analysis_recovery.py`): the complaint goes to manual review;
- a person's choice: the tenant admin (`PUT /complaints/{id}/department`).

So the rule "a manual choice is never overwritten" lives in one place, as for
the priority level in `ComplaintPriorityAssignment`. Only a department of this
tenant can be set: the AI may only suggest ones from its snapshot, and a
person may only choose an active one. Every change dispatches
`ComplaintRoutedToDepartment`; a result that is ignored changes nothing and
dispatches nothing.
"""

from uuid import UUID

from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintDepartmentNotAssignable
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintRoutedToDepartment
from core_service.complaint_lifecycle.complaint_enums import DepartmentRoutingState
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintDepartmentRoutingWriter,
)
from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentReader


class ComplaintDepartmentRouting:
    def __init__(
        self,
        complaint_department_routing_writer: ComplaintDepartmentRoutingWriter,
        department_reader: DepartmentReader,
        domain_event_dispatcher: DomainEventDispatcher,
    ) -> None:
        self._writer = complaint_department_routing_writer
        self._department_reader = department_reader
        self._domain_event_dispatcher = domain_event_dispatcher

    def route_from_ai_analysis(self, complaint_id: UUID, suggested_department_id: UUID | None, is_unclassified: bool) -> bool:
        """Returns False when the result is ignored because a person already chose the department."""
        if self._writer.lock_department_routing_state(complaint_id) is DepartmentRoutingState.ROUTED_MANUALLY:
            return False
        # The suggestion came from the snapshot at submission time (ADR-009). It may have been
        # deactivated since, which is fine; only a department that never existed goes to review.
        suggested = self._department_reader.find_department(suggested_department_id) if suggested_department_id else None
        if is_unclassified or suggested is None:
            self._route(complaint_id, None, DepartmentRoutingState.UNCLASSIFIED_NEEDS_REVIEW, routed_by_account_id=None)
        else:
            self._route(complaint_id, suggested.department_id, DepartmentRoutingState.ROUTED_BY_AI, routed_by_account_id=None)
        return True

    def mark_unclassified_for_overdue_analysis(self, complaint_id: UUID) -> bool:
        """Returns False when a result or a manual choice arrived first."""
        if self._writer.lock_department_routing_state(complaint_id) is not DepartmentRoutingState.AWAITING_ANALYSIS:
            return False
        self._route(complaint_id, None, DepartmentRoutingState.UNCLASSIFIED_NEEDS_REVIEW, routed_by_account_id=None)
        return True

    def route_manually(self, complaint_id: UUID, department_id: UUID, routed_by_account_id: UUID) -> None:
        self._writer.lock_department_routing_state(complaint_id)
        chosen = self._department_reader.find_department(department_id)
        if chosen is None or not chosen.is_active:
            raise ComplaintDepartmentNotAssignable(department_id)
        self._route(complaint_id, department_id, DepartmentRoutingState.ROUTED_MANUALLY, routed_by_account_id)

    def _route(
        self,
        complaint_id: UUID,
        department_id: UUID | None,
        department_routing_state: DepartmentRoutingState,
        routed_by_account_id: UUID | None,
    ) -> None:
        self._writer.route_to_department(complaint_id, department_id, department_routing_state)
        self._domain_event_dispatcher.dispatch(
            ComplaintRoutedToDepartment(complaint_id, department_id, department_routing_state, routed_by_account_id)
        )
