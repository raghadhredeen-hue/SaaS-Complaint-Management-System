"""In-memory implementation of `ComplaintStatusTransitionAppender` and `ComplaintStatusTransitionReader`.

Like the real table, it only grows: there is no way to change or remove a row.
"""

from uuid import UUID

from core_service.complaint_lifecycle.complaint_status_transition import ComplaintStatusTransition


class InMemoryComplaintStatusTransitionRepository:
    def __init__(self) -> None:
        self._transitions: list[ComplaintStatusTransition] = []

    def append_transition(self, transition: ComplaintStatusTransition) -> None:
        self._transitions.append(transition)

    def list_transitions_of_complaint(self, complaint_id: UUID) -> list[ComplaintStatusTransition]:
        return sorted(
            (transition for transition in self._transitions if transition.complaint_id == complaint_id),
            key=lambda transition: transition.changed_at,
        )
