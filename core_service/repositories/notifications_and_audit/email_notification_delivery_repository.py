"""`SqlAlchemyEmailNotificationDeliveryRepository`: implements the queue and the relay store of the email outbox."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from core_service.notifications_and_audit.email_notification_delivery import (
    EmailNotificationDelivery,
    EmailNotificationDeliveryStatus,
    QueuedEmailNotification,
)
from core_service.repositories.notifications_and_audit.email_notification_delivery_tables import (
    EmailNotificationDeliveryRow,
)

MAXIMUM_STORED_FAILURE_REASON_LENGTH = 1000


class SqlAlchemyEmailNotificationDeliveryRepository:
    def __init__(self, database_session: Session, row_class: type = EmailNotificationDeliveryRow) -> None:
        """A tenant's outbox; with `PlatformEmailNotificationDeliveryRow`, the platform's own (step 7b)."""
        self._session = database_session
        self._row = row_class

    def queue_email_notification(self, queued: QueuedEmailNotification) -> None:
        self._session.add(
            self._row(
                email_notification_delivery_id=queued.email_notification_delivery_id,
                complaint_id=queued.complaint_id,
                email_notification_kind=queued.email_notification_kind.value,
                recipient_address=queued.recipient_address,
                email_subject=queued.email_subject,
                html_body=queued.html_body,
                delivery_status=EmailNotificationDeliveryStatus.PENDING,
                attempt_count=0,
                queued_at=queued.queued_at,
                next_attempt_at=queued.queued_at,
            )
        )
        self._session.flush()

    def claim_next_due_delivery(self, now: datetime) -> EmailNotificationDelivery | None:
        row = self._session.scalars(
            select(self._row)
            .where(
                self._row.delivery_status == EmailNotificationDeliveryStatus.PENDING,
                self._row.next_attempt_at <= now,
            )
            .order_by(self._row.next_attempt_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        ).first()
        if row is None:
            return None
        return EmailNotificationDelivery(
            email_notification_delivery_id=row.email_notification_delivery_id,
            recipient_address=row.recipient_address,
            email_subject=row.email_subject,
            html_body=row.html_body,
            attempt_count=row.attempt_count,
        )

    def record_delivery_sent(self, email_notification_delivery_id: UUID, sent_at: datetime) -> None:
        self._update(
            email_notification_delivery_id,
            delivery_status=EmailNotificationDeliveryStatus.SENT,
            attempt_count=self._row.attempt_count + 1,
            sent_at=sent_at,
        )

    def record_delivery_attempt_failed(
        self, email_notification_delivery_id: UUID, failure_reason: str, next_attempt_at: datetime | None
    ) -> None:
        values: dict[str, object] = {
            "attempt_count": self._row.attempt_count + 1,
            "last_failure_reason": failure_reason[:MAXIMUM_STORED_FAILURE_REASON_LENGTH],
        }
        if next_attempt_at is None:
            values["delivery_status"] = EmailNotificationDeliveryStatus.FAILED
        else:
            values["next_attempt_at"] = next_attempt_at
        self._update(email_notification_delivery_id, **values)

    def _update(self, email_notification_delivery_id: UUID, **values: object) -> None:
        self._session.execute(
            update(self._row)
            .where(self._row.email_notification_delivery_id == email_notification_delivery_id)
            .values(**values)
        )
