"""In-memory implementation of the email outbox interfaces (`email_notification_delivery_repository_protocols.py`)."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from core_service.notifications_and_audit.email_notification_delivery import (
    EmailNotificationDelivery,
    EmailNotificationDeliveryStatus,
    QueuedEmailNotification,
)


@dataclass
class StoredEmailNotificationDelivery:
    queued: QueuedEmailNotification
    delivery_status: EmailNotificationDeliveryStatus
    attempt_count: int
    next_attempt_at: datetime
    sent_at: datetime | None = None
    last_failure_reason: str | None = None


class InMemoryEmailNotificationDeliveryRepository:
    def __init__(self) -> None:
        self.deliveries: dict[UUID, StoredEmailNotificationDelivery] = {}

    def queue_email_notification(self, queued: QueuedEmailNotification) -> None:
        self.deliveries[queued.email_notification_delivery_id] = StoredEmailNotificationDelivery(
            queued, EmailNotificationDeliveryStatus.PENDING, attempt_count=0, next_attempt_at=queued.queued_at
        )

    def claim_next_due_delivery(self, now: datetime) -> EmailNotificationDelivery | None:
        due = [
            stored for stored in self.deliveries.values()
            if stored.delivery_status is EmailNotificationDeliveryStatus.PENDING and stored.next_attempt_at <= now
        ]
        if not due:
            return None
        stored = min(due, key=lambda item: item.next_attempt_at)
        return EmailNotificationDelivery(
            stored.queued.email_notification_delivery_id, stored.queued.recipient_address,
            stored.queued.email_subject, stored.queued.html_body, stored.attempt_count,
        )

    def record_delivery_sent(self, email_notification_delivery_id: UUID, sent_at: datetime) -> None:
        stored = self.deliveries[email_notification_delivery_id]
        stored.delivery_status, stored.sent_at = EmailNotificationDeliveryStatus.SENT, sent_at
        stored.attempt_count += 1

    def record_delivery_attempt_failed(
        self, email_notification_delivery_id: UUID, failure_reason: str, next_attempt_at: datetime | None
    ) -> None:
        stored = self.deliveries[email_notification_delivery_id]
        stored.attempt_count += 1
        stored.last_failure_reason = failure_reason
        if next_attempt_at is None:
            stored.delivery_status = EmailNotificationDeliveryStatus.FAILED
        else:
            stored.next_attempt_at = next_attempt_at
