"""SQLAlchemy mapping of `email_notification_deliveries`: the email outbox (migration 0008, FR-22). Only the repository uses it.

`email_notification_kind` is a string column, like `permission_code`: a new kind
of email needs no database migration.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from core_service.notifications_and_audit.email_notification_delivery import (
    MAXIMUM_EMAIL_NOTIFICATION_KIND_LENGTH,
    MAXIMUM_RECIPIENT_ADDRESS_LENGTH,
    EmailNotificationDeliveryStatus,
)
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable, stored_enum_values


class EmailNotificationDeliveryRow(TenantDatabaseTable):
    __tablename__ = "email_notification_deliveries"
    __table_args__ = (
        CheckConstraint("attempt_count >= 0", name="email_notification_deliveries_attempt_count_not_negative"),
        Index("email_notification_deliveries_by_status_and_due_time", "delivery_status", "next_attempt_at"),
    )

    email_notification_delivery_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    complaint_id: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey("complaints.complaint_id", ondelete="RESTRICT"))
    email_notification_kind: Mapped[str] = mapped_column(String(MAXIMUM_EMAIL_NOTIFICATION_KIND_LENGTH))
    recipient_address: Mapped[str] = mapped_column(String(MAXIMUM_RECIPIENT_ADDRESS_LENGTH))
    email_subject: Mapped[str] = mapped_column(Text)
    html_body: Mapped[str] = mapped_column(Text)
    delivery_status: Mapped[EmailNotificationDeliveryStatus] = mapped_column(
        Enum(EmailNotificationDeliveryStatus, name="email_notification_delivery_status", values_callable=stored_enum_values)
    )
    attempt_count: Mapped[int] = mapped_column(Integer)
    queued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_failure_reason: Mapped[str | None] = mapped_column(Text)
