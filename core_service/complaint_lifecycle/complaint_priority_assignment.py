"""`ComplaintPriorityAssignment`: the only writer of a complaint's priority level (FR-13, FR-14, ADR-016).

Three paths set the priority, and all of them go through here:
- the AI result (`ai_analysis_result_application.py`);
- the fallback when no result arrived in time (`overdue_analysis_recovery.py`);
- a person's choice: the tenant admin or a delegated employee (`PUT /complaints/{id}/priority-level`).

So the rule "a manual choice is never overwritten" lives in one place. Every
change dispatches `ComplaintPriorityLevelAssigned`; a result that is ignored
changes nothing and dispatches nothing.
"""

from uuid import UUID

from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintPriorityLevelNotAssignable
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintPriorityLevelAssigned
from core_service.complaint_lifecycle.complaint_enums import PriorityAssignmentState
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintPriorityAssignmentWriter,
)
from core_service.repositories.tenant_setup.priority_level_repository_protocols import PriorityLevelReader


class ComplaintPriorityAssignment:
    def __init__(
        self,
        complaint_priority_assignment_writer: ComplaintPriorityAssignmentWriter,
        priority_level_reader: PriorityLevelReader,
        domain_event_dispatcher: DomainEventDispatcher,
    ) -> None:
        self._complaint_priority_assignment_writer = complaint_priority_assignment_writer
        self._priority_level_reader = priority_level_reader
        self._domain_event_dispatcher = domain_event_dispatcher

    def assign_from_ai_analysis(
        self, complaint_id: UUID, priority_level_id: UUID, priority_assessment_failed: bool
    ) -> bool:
        """Returns False when the result is ignored because a person already chose the level."""
        current_state = self._complaint_priority_assignment_writer.lock_priority_assignment_state(complaint_id)
        if current_state is PriorityAssignmentState.ASSIGNED_MANUALLY:
            return False

        # The level came from the snapshot at submission time (ADR-009). It may have been
        # deactivated since, which is fine; only a level that never existed falls back.
        if priority_assessment_failed or self._priority_level_reader.find_priority_level(priority_level_id) is None:
            fallback_level = self._priority_level_reader.get_fallback_priority_level()
            self._assign(
                complaint_id, fallback_level.priority_level_id, PriorityAssignmentState.DEFAULTED_NEEDS_REVIEW,
                assigned_by_account_id=None,
            )
            return True

        self._assign(complaint_id, priority_level_id, PriorityAssignmentState.ASSIGNED_BY_AI, assigned_by_account_id=None)
        return True

    def assign_fallback_for_overdue_analysis(self, complaint_id: UUID) -> bool:
        """Returns False when a result or a manual choice arrived first."""
        current_state = self._complaint_priority_assignment_writer.lock_priority_assignment_state(complaint_id)
        if current_state is not PriorityAssignmentState.AWAITING_ANALYSIS:
            return False
        fallback_level = self._priority_level_reader.get_fallback_priority_level()
        self._assign(
            complaint_id, fallback_level.priority_level_id, PriorityAssignmentState.DEFAULTED_NEEDS_REVIEW,
            assigned_by_account_id=None,
        )
        return True

    def assign_manually(self, complaint_id: UUID, priority_level_id: UUID, assigned_by_account_id: UUID) -> None:
        self._complaint_priority_assignment_writer.lock_priority_assignment_state(complaint_id)
        chosen_level = self._priority_level_reader.find_priority_level(priority_level_id)
        if chosen_level is None or not chosen_level.is_active:
            raise ComplaintPriorityLevelNotAssignable(priority_level_id)
        self._assign(complaint_id, priority_level_id, PriorityAssignmentState.ASSIGNED_MANUALLY, assigned_by_account_id)

    def _assign(
        self,
        complaint_id: UUID,
        priority_level_id: UUID,
        priority_assignment_state: PriorityAssignmentState,
        assigned_by_account_id: UUID | None,
    ) -> None:
        self._complaint_priority_assignment_writer.assign_priority_level(
            complaint_id, priority_level_id, priority_assignment_state
        )
        self._domain_event_dispatcher.dispatch(
            ComplaintPriorityLevelAssigned(complaint_id, priority_level_id, priority_assignment_state, assigned_by_account_id)
        )
