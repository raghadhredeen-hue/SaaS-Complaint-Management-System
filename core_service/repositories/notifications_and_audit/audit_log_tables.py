"""SQLAlchemy mapping of `audit_log_entries` (migrations 0008 and 0009, FR-23). Only the repository uses it.

The table is append-only: a database trigger refuses UPDATE, DELETE and
TRUNCATE, as for `complaint_status_transitions`. `complaint_id` is empty only
for an organization action (`ORGANIZATION_AUDIT_LOG_ACTIONS`).
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from core_service.notifications_and_audit.audit_log_entry import ORGANIZATION_AUDIT_LOG_ACTIONS, AuditLogAction
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable, stored_enum_values


class AuditLogEntryRow(TenantDatabaseTable):
    __tablename__ = "audit_log_entries"
    __table_args__ = (
        Index("audit_log_entries_by_complaint_and_time", "complaint_id", "performed_at"),
        CheckConstraint(
            "complaint_id IS NOT NULL OR audit_log_action::text IN ("
            + ", ".join(f"'{action.value}'" for action in sorted(ORGANIZATION_AUDIT_LOG_ACTIONS))
            + ")",
            name="audit_log_entries_complaint_actions_name_a_complaint",
        ),
    )

    audit_log_entry_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    complaint_id: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey("complaints.complaint_id", ondelete="RESTRICT"))
    audit_log_action: Mapped[AuditLogAction] = mapped_column(
        Enum(AuditLogAction, name="audit_log_action", values_callable=stored_enum_values)
    )
    performed_by_account_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT")
    )
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    action_details: Mapped[dict] = mapped_column(JSONB)
