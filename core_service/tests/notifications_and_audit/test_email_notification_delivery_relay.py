"""The outbox relay (FR-22): sends what is due, retries a failure later with a growing wait, and gives up after the last attempt."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from core_service.notifications_and_audit.email_notification_delivery import (
    EmailNotificationDeliveryStatus,
    EmailNotificationKind,
    QueuedEmailNotification,
)
from core_service.notifications_and_audit.email_notification_delivery_relay import (
    MAXIMUM_DELIVERY_ATTEMPTS,
    EmailNotificationDeliveryRelay,
    retry_delay_after,
)
from core_service.tests.in_memory_repositories.in_memory_email_notification_delivery_repository import (
    InMemoryEmailNotificationDeliveryRepository,
)

START = datetime(2026, 11, 18, 9, 0, tzinfo=UTC)


class Clock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now


class EmailSenderThatFailsFor:
    """Raises for the listed recipients, as an unreachable SMTP server would; records what it sent."""

    def __init__(self, *failing_recipients: str) -> None:
        self.failing_recipients = set(failing_recipients)
        self.sent: list[str] = []

    def send_email(self, recipient_address: str, subject: str, html_body: str) -> None:
        if recipient_address in self.failing_recipients:
            raise ConnectionRefusedError("SMTP server unreachable")
        self.sent.append(recipient_address)


@pytest.fixture
def outbox() -> InMemoryEmailNotificationDeliveryRepository:
    return InMemoryEmailNotificationDeliveryRepository()


@pytest.fixture
def clock() -> Clock:
    return Clock()


def _queue(outbox, recipient: str, queued_at: datetime = START):
    queued = QueuedEmailNotification(
        uuid4(), uuid4(), EmailNotificationKind.COMPLAINT_STATUS_TRANSITION_FOR_CUSTOMER, recipient, "subject", "<p>body</p>", queued_at
    )
    outbox.queue_email_notification(queued)
    return outbox.deliveries[queued.email_notification_delivery_id]


def test_a_due_email_is_sent_and_recorded_as_sent(outbox, clock) -> None:
    stored = _queue(outbox, "customer@north.test")
    sender = EmailSenderThatFailsFor()
    relay = EmailNotificationDeliveryRelay(outbox, sender, clock)

    assert relay.send_next_due_delivery() is True
    assert relay.send_next_due_delivery() is False  # nothing else is due

    assert sender.sent == ["customer@north.test"]
    assert (stored.delivery_status, stored.attempt_count, stored.sent_at) == (EmailNotificationDeliveryStatus.SENT, 1, START)


def test_a_failed_attempt_stays_pending_and_is_retried_after_a_wait(outbox, clock) -> None:
    stored = _queue(outbox, "customer@north.test")
    sender = EmailSenderThatFailsFor("customer@north.test")
    relay = EmailNotificationDeliveryRelay(outbox, sender, clock)

    relay.send_next_due_delivery()

    assert stored.delivery_status is EmailNotificationDeliveryStatus.PENDING
    assert stored.attempt_count == 1
    assert stored.next_attempt_at == START + retry_delay_after(1)
    assert "SMTP server unreachable" in stored.last_failure_reason
    assert relay.send_next_due_delivery() is False  # not due before the wait ends

    sender.failing_recipients.clear()  # the SMTP server is back
    clock.now = stored.next_attempt_at
    relay.send_next_due_delivery()

    assert (stored.delivery_status, stored.attempt_count, sender.sent) == (
        EmailNotificationDeliveryStatus.SENT, 2, ["customer@north.test"],
    )


def test_the_wait_doubles_after_each_failure() -> None:
    assert [retry_delay_after(attempt) for attempt in (1, 2, 3, 4)] == [
        timedelta(minutes=1), timedelta(minutes=2), timedelta(minutes=4), timedelta(minutes=8),
    ]


def test_after_the_last_attempt_the_email_is_failed_and_keeps_its_reason(outbox, clock) -> None:
    stored = _queue(outbox, "customer@north.test")
    relay = EmailNotificationDeliveryRelay(outbox, EmailSenderThatFailsFor("customer@north.test"), clock)

    for _ in range(MAXIMUM_DELIVERY_ATTEMPTS):
        clock.now = stored.next_attempt_at
        relay.send_next_due_delivery()

    assert (stored.delivery_status, stored.attempt_count) == (EmailNotificationDeliveryStatus.FAILED, MAXIMUM_DELIVERY_ATTEMPTS)
    assert "SMTP server unreachable" in stored.last_failure_reason
    clock.now += timedelta(days=1)
    assert relay.send_next_due_delivery() is False  # never retried again


def test_one_failing_email_does_not_hold_back_the_next_one(outbox, clock) -> None:
    _queue(outbox, "unreachable@north.test", queued_at=START - timedelta(seconds=2))
    _queue(outbox, "customer@north.test", queued_at=START - timedelta(seconds=1))
    sender = EmailSenderThatFailsFor("unreachable@north.test")
    relay = EmailNotificationDeliveryRelay(outbox, sender, clock)

    while relay.send_next_due_delivery():
        pass

    assert sender.sent == ["customer@north.test"]
