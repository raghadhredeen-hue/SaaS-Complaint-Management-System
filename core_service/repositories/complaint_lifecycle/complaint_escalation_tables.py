"""SQLAlchemy mapping of `complaint_escalations` (migration 0018, FR-39), and its repository."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, Uuid, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from core_service.complaint_lifecycle.complaint_escalation import (
    MAXIMUM_ESCALATION_REASON_LENGTH,
    ComplaintEscalation,
    ComplaintEscalationFacts,
)
from core_service.repositories.complaint_lifecycle.complaint_tables import ComplaintRow
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable


class ComplaintEscalationRow(TenantDatabaseTable):
    __tablename__ = "complaint_escalations"
    __table_args__ = (Index("complaint_escalations_by_complaint", "complaint_id", "escalated_at"),)

    complaint_escalation_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    complaint_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("complaints.complaint_id", ondelete="RESTRICT"))
    escalated_by_account_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT")
    )
    escalation_reason: Mapped[str] = mapped_column(String(MAXIMUM_ESCALATION_REASON_LENGTH))
    escalated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SqlAlchemyComplaintEscalationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def lock_complaint_for_escalation(self, complaint_id: UUID) -> ComplaintEscalationFacts:
        status, assigned_employee_account_id = self._session.execute(
            select(ComplaintRow.status, ComplaintRow.assigned_employee_account_id)
            .where(ComplaintRow.complaint_id == complaint_id)
            .with_for_update()
        ).one()
        return ComplaintEscalationFacts(status, assigned_employee_account_id)

    def add_complaint_escalation(self, escalation: ComplaintEscalation) -> None:
        self._session.add(ComplaintEscalationRow(
            complaint_escalation_id=escalation.complaint_escalation_id,
            complaint_id=escalation.complaint_id,
            escalated_by_account_id=escalation.escalated_by_account_id,
            escalation_reason=escalation.escalation_reason,
            escalated_at=escalation.escalated_at,
        ))
        self._session.flush()

    def list_complaint_escalations(self, complaint_id: UUID) -> list[ComplaintEscalation]:
        rows = self._session.scalars(
            select(ComplaintEscalationRow)
            .where(ComplaintEscalationRow.complaint_id == complaint_id)
            .order_by(ComplaintEscalationRow.escalated_at, ComplaintEscalationRow.complaint_escalation_id)
        )
        return [
            ComplaintEscalation(
                row.complaint_escalation_id, row.complaint_id, row.escalated_by_account_id, row.escalation_reason,
                row.escalated_at,
            )
            for row in rows
        ]
