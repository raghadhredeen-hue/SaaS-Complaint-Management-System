"""`SqlAlchemyComplaintStatusTransitionRepository`: implements the appender and the reader (D15)."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from core_service.complaint_lifecycle.complaint_status_transition import ComplaintStatusTransition
from core_service.repositories.complaint_lifecycle.complaint_status_transition_tables import (
    ComplaintStatusTransitionRow,
)


class SqlAlchemyComplaintStatusTransitionRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def append_transition(self, transition: ComplaintStatusTransition) -> None:
        self._session.add(
            ComplaintStatusTransitionRow(
                complaint_status_transition_id=transition.complaint_status_transition_id,
                complaint_id=transition.complaint_id,
                previous_status=transition.previous_status,
                new_status=transition.new_status,
                changed_by_account_id=transition.changed_by_account_id,
                changed_at=transition.changed_at,
                transition_reason=transition.transition_reason,
            )
        )
        self._session.flush()

    def list_transitions_of_complaint(self, complaint_id: UUID) -> list[ComplaintStatusTransition]:
        rows = self._session.scalars(
            select(ComplaintStatusTransitionRow)
            .where(ComplaintStatusTransitionRow.complaint_id == complaint_id)
            .order_by(ComplaintStatusTransitionRow.changed_at)
        ).all()
        return [
            ComplaintStatusTransition(
                complaint_status_transition_id=row.complaint_status_transition_id,
                complaint_id=row.complaint_id,
                previous_status=row.previous_status,
                new_status=row.new_status,
                changed_by_account_id=row.changed_by_account_id,
                changed_at=row.changed_at,
                transition_reason=row.transition_reason,
            )
            for row in rows
        ]
