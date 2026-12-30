"""`ComplaintStatusTransitionRecorder`: the only writer of a complaint's status (FR-16, FR-29, ADR-015).

In one transaction it:
1. locks the complaint row and reads the current status, so two people moving
   the same complaint at once are handled one after the other;
2. asks the policy whether the transition is allowed;
3. appends the status transition;
4. updates `complaints.status`, which is only a copy of the latest transition;
5. dispatches `ComplaintStatusTransitionRecorded`.

It sends no email and writes no audit entry (SRP): those react to the event.
Complaint submission, the status-transition route and the resolution use case
call it; nothing else changes the status.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from core_service.complaint_lifecycle.complaint_domain_events import ComplaintStatusTransitionRecorded
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_status_transition import ComplaintStatusTransition
from core_service.complaint_lifecycle.complaint_status_transition_requirements import ProposedStatusTransition
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintCurrentStatusWriter,
)
from core_service.repositories.complaint_lifecycle.complaint_status_transition_repository_protocols import (
    ComplaintStatusTransitionAppender,
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


class ComplaintStatusTransitionRecorder:
    def __init__(
        self,
        complaint_current_status_writer: ComplaintCurrentStatusWriter,
        complaint_status_transition_appender: ComplaintStatusTransitionAppender,
        complaint_status_transition_policy: ComplaintStatusTransitionPolicy,
        domain_event_dispatcher: DomainEventDispatcher,
        current_time: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._complaint_current_status_writer = complaint_current_status_writer
        self._complaint_status_transition_appender = complaint_status_transition_appender
        self._complaint_status_transition_policy = complaint_status_transition_policy
        self._domain_event_dispatcher = domain_event_dispatcher
        self._current_time = current_time

    def record_transition(
        self,
        complaint_id: UUID,
        new_status: ComplaintStatus,
        changed_by_account_id: UUID,
        transition_reason: str | None = None,
        resolution_summary: str | None = None,
    ) -> ComplaintStatusTransition:
        previous_status = self._complaint_current_status_writer.lock_current_status(complaint_id)
        transition = self._append_allowed_transition(
            ProposedStatusTransition(previous_status, new_status, _cleaned(transition_reason), resolution_summary),
            complaint_id,
            changed_by_account_id,
        )
        self._complaint_current_status_writer.set_current_status(complaint_id, new_status)
        return transition

    def record_registration(self, complaint_id: UUID, customer_account_id: UUID) -> ComplaintStatusTransition:
        """The first status transition. Complaint submission has just saved the complaint as `new`.

        Only the customer submits a complaint (FR-10), so the customer always made this change.
        """
        return self._append_allowed_transition(
            ProposedStatusTransition(None, ComplaintStatus.NEW), complaint_id, customer_account_id
        )

    def _append_allowed_transition(
        self, proposed_transition: ProposedStatusTransition, complaint_id: UUID, changed_by_account_id: UUID
    ) -> ComplaintStatusTransition:
        self._complaint_status_transition_policy.ensure_allowed(proposed_transition)
        transition = ComplaintStatusTransition(
            complaint_status_transition_id=uuid4(),
            complaint_id=complaint_id,
            previous_status=proposed_transition.previous_status,
            new_status=proposed_transition.new_status,
            changed_by_account_id=changed_by_account_id,
            changed_at=self._current_time(),
            transition_reason=proposed_transition.transition_reason,
        )
        self._complaint_status_transition_appender.append_transition(transition)
        self._domain_event_dispatcher.dispatch(
            ComplaintStatusTransitionRecorded(
                complaint_status_transition_id=transition.complaint_status_transition_id,
                complaint_id=transition.complaint_id,
                previous_status=transition.previous_status,
                new_status=transition.new_status,
                changed_by_account_id=transition.changed_by_account_id,
                changed_at=transition.changed_at,
            )
        )
        return transition


def _cleaned(transition_reason: str | None) -> str | None:
    if transition_reason is None:
        return None
    return transition_reason.strip() or None
