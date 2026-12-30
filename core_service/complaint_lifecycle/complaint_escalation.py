"""`ComplaintEscalation` and `ComplaintEscalationRecorder`: the assigned employee raises a complaint to the tenant admins (FR-39).

An escalation is a record with its reason, not a status: the complaint keeps its status,
its assignment and its department. Only the employee the complaint is assigned to escalates
it (holding `complaint_escalations.raise`), and not once it is closed; it may be escalated
again later. The tenant admins are told by email (`notification_rules.py`) and the audit
log records it, both in the same transaction. The staff see the escalations in the
complaint's panel; the customer never does.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4

from core_service.complaint_lifecycle.complaint_domain_errors import (
    ComplaintClosedForEscalation,
    ComplaintEscalationNotAllowed,
)
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintEscalatedToTenantAdmin
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher

MAXIMUM_ESCALATION_REASON_LENGTH = 1000  # the request DTO and the column both use this value


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class ComplaintEscalation:
    complaint_escalation_id: UUID
    complaint_id: UUID
    escalated_by_account_id: UUID
    escalation_reason: str
    escalated_at: datetime


@dataclass(frozen=True, slots=True)
class ComplaintEscalationFacts:
    status: ComplaintStatus
    assigned_employee_account_id: UUID | None


class ComplaintEscalationRepository(Protocol):
    def lock_complaint_for_escalation(self, complaint_id: UUID) -> ComplaintEscalationFacts: ...

    def add_complaint_escalation(self, escalation: ComplaintEscalation) -> None: ...

    def list_complaint_escalations(self, complaint_id: UUID) -> list[ComplaintEscalation]:
        """Oldest first."""
        ...


class ComplaintEscalationRecorder:
    def __init__(
        self,
        complaint_escalation_repository: ComplaintEscalationRepository,
        domain_event_dispatcher: DomainEventDispatcher,
        current_time: Callable[[], datetime] = _utc_now,
        new_escalation_id: Callable[[], UUID] = uuid4,
    ) -> None:
        self._repository = complaint_escalation_repository
        self._dispatcher = domain_event_dispatcher
        self._current_time = current_time
        self._new_escalation_id = new_escalation_id

    def escalate_to_tenant_admin(
        self, complaint_id: UUID, escalated_by_account_id: UUID, escalation_reason: str
    ) -> ComplaintEscalation:
        facts = self._repository.lock_complaint_for_escalation(complaint_id)
        if facts.assigned_employee_account_id != escalated_by_account_id:
            raise ComplaintEscalationNotAllowed(complaint_id)
        if facts.status is ComplaintStatus.CLOSED:
            raise ComplaintClosedForEscalation(complaint_id)
        escalation = ComplaintEscalation(
            complaint_escalation_id=self._new_escalation_id(),
            complaint_id=complaint_id,
            escalated_by_account_id=escalated_by_account_id,
            escalation_reason=escalation_reason,
            escalated_at=self._current_time(),
        )
        self._repository.add_complaint_escalation(escalation)
        self._dispatcher.dispatch(ComplaintEscalatedToTenantAdmin(
            complaint_id, escalation.complaint_escalation_id, escalated_by_account_id, escalation_reason
        ))
        return escalation

    def list_complaint_escalations(self, complaint_id: UUID) -> list[ComplaintEscalation]:
        return self._repository.list_complaint_escalations(complaint_id)
