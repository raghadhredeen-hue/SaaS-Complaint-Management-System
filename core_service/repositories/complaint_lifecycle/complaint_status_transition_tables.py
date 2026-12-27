"""SQLAlchemy mapping of `complaint_status_transitions` (migration 0004, ADR-015). Only the repository uses it.

The table is append-only: a database trigger refuses UPDATE, DELETE and TRUNCATE.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_status_transition import MAXIMUM_TRANSITION_REASON_LENGTH
from core_service.repositories.complaint_lifecycle.complaint_tables import ComplaintRow
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable, stored_enum_values

_complaint_status_type = Enum(
    ComplaintStatus,
    name="complaint_status",
    values_callable=stored_enum_values,
    create_type=False,  # created with the complaints table (migration 0002)
)


class ComplaintStatusTransitionRow(TenantDatabaseTable):
    __tablename__ = "complaint_status_transitions"
    __table_args__ = (
        CheckConstraint(
            "previous_status IS DISTINCT FROM new_status",
            name="complaint_status_transitions_status_changes",
        ),
        CheckConstraint(
            f"char_length(transition_reason) <= {MAXIMUM_TRANSITION_REASON_LENGTH}",
            name="complaint_status_transitions_reason_length",
        ),
        Index("complaint_status_transitions_by_complaint_and_time", "complaint_id", "changed_at"),
    )

    complaint_status_transition_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    complaint_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey(ComplaintRow.complaint_id, ondelete="RESTRICT"))
    previous_status: Mapped[ComplaintStatus | None] = mapped_column(_complaint_status_type)
    new_status: Mapped[ComplaintStatus] = mapped_column(_complaint_status_type)
    changed_by_account_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT")
    )
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    transition_reason: Mapped[str | None] = mapped_column(Text)
