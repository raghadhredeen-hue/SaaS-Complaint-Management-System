"""SQLAlchemy mapping of `complaint_escalations` (migration 0018, FR-39), and its repository."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from core_service.complaint_lifecycle.complaint_escalation import (
    MAXIMUM_ESCALATION_REASON_LENGTH,
)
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
