"""Interfaces on the email outbox (FR-22).

Queuing (by a notification rule, inside the change's transaction) and relaying
(by the relay process) are separate (ISP).
"""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from core_service.notifications_and_audit.email_notification_delivery import (
    EmailNotificationDelivery,
    QueuedEmailNotification,
)


class EmailNotificationQueue(Protocol):
    def queue_email_notification(self, queued: QueuedEmailNotification) -> None:
        """Adds a `pending` delivery, due at once."""
        ...


class EmailNotificationDeliveryRelayStore(Protocol):
    def claim_next_due_delivery(self, now: datetime) -> EmailNotificationDelivery | None:
        """The oldest due `pending` delivery, locked until the transaction ends.

        A delivery locked by another relay is skipped, so two relays never send the same email at once.
        """
        ...

    def record_delivery_sent(self, email_notification_delivery_id: UUID, sent_at: datetime) -> None: ...

    def record_delivery_attempt_failed(
        self, email_notification_delivery_id: UUID, failure_reason: str, next_attempt_at: datetime | None
    ) -> None:
        """`next_attempt_at` None: no attempt is left, the delivery becomes `failed`."""
        ...
