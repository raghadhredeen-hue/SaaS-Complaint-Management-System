"""`EmailNotificationDeliveryRelay`: sends the queued emails of the outbox and records each outcome (FR-22).

It runs in its own process (`email_notification_delivery_entrypoint.py`), one
delivery per transaction: claim the next due delivery, send it, record `sent`
or the failure, commit. A failed attempt is retried later, each time after a
longer wait; after `MAXIMUM_DELIVERY_ATTEMPTS` the delivery becomes `failed`
and keeps its last failure reason.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from core_service.email_delivery.email_sender_protocol import EmailSender
from core_service.notifications_and_audit.email_notification_delivery import EmailNotificationDelivery
from core_service.repositories.notifications_and_audit.email_notification_delivery_repository_protocols import (
    EmailNotificationDeliveryRelayStore,
)

logger = logging.getLogger(__name__)

MAXIMUM_DELIVERY_ATTEMPTS = 5
FIRST_RETRY_DELAY = timedelta(minutes=1)  # then 2, 4 and 8 minutes


def retry_delay_after(attempt_number: int) -> timedelta:
    """The wait after the given failed attempt (1-based): it doubles after each failure."""
    return FIRST_RETRY_DELAY * (2 ** (attempt_number - 1))


class EmailNotificationDeliveryRelay:
    def __init__(
        self,
        relay_store: EmailNotificationDeliveryRelayStore,
        email_sender: EmailSender,
        current_time: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._relay_store = relay_store
        self._email_sender = email_sender
        self._current_time = current_time

    def send_next_due_delivery(self) -> bool:
        """Returns False when no delivery is due."""
        delivery = self._relay_store.claim_next_due_delivery(self._current_time())
        if delivery is None:
            return False
        try:
            self._email_sender.send_email(delivery.recipient_address, delivery.email_subject, delivery.html_body)
        except Exception as error:  # any sending failure is recorded; the next delivery still goes
            self._record_failed_attempt(delivery, error)
        else:
            self._relay_store.record_delivery_sent(delivery.email_notification_delivery_id, self._current_time())
        return True

    def _record_failed_attempt(self, delivery: EmailNotificationDelivery, error: Exception) -> None:
        attempt_number = delivery.attempt_count + 1
        attempts_left = attempt_number < MAXIMUM_DELIVERY_ATTEMPTS
        next_attempt_at = self._current_time() + retry_delay_after(attempt_number) if attempts_left else None
        logger.warning(
            "Email %s: attempt %d of %d failed (%s).",
            delivery.email_notification_delivery_id, attempt_number, MAXIMUM_DELIVERY_ATTEMPTS, error,
        )
        self._relay_store.record_delivery_attempt_failed(
            delivery.email_notification_delivery_id, f"{type(error).__name__}: {error}", next_attempt_at
        )
