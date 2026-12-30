"""Interfaces on the status transitions (ADR-015, D15).

Appending and reading are separate (ISP). Neither has an update or delete
method: status transitions can only be added. Every implementation must pass
`tests/complaint_lifecycle/test_complaint_status_transition_repository_contract.py` (LSP).
"""

from typing import Protocol
from uuid import UUID

from core_service.complaint_lifecycle.complaint_status_transition import ComplaintStatusTransition


class ComplaintStatusTransitionAppender(Protocol):
    def append_transition(self, transition: ComplaintStatusTransition) -> None: ...


class ComplaintStatusTransitionReader(Protocol):
    def list_transitions_of_complaint(self, complaint_id: UUID) -> list[ComplaintStatusTransition]:
        """Oldest first."""
        ...
