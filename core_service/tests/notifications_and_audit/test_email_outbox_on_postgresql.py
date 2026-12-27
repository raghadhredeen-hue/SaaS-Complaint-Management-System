"""The email outbox on PostgreSQL (FR-22, TEST_POSTGRESQL_ADMIN_URL; skipped otherwise).

- Two relays never claim the same email at once (`FOR UPDATE SKIP LOCKED`).

Sprint 1 (account management): the tests that queue an email with a complaint's status change return with the
notifications (Sprint 6). The relay's failure and retry are tested without a database
(`test_email_notification_delivery_relay.py`).
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database


def test_two_relays_never_claim_the_same_email(provisioned_tenant_database_urls) -> None:
    """Needs committed data seen by two connections, so it uses the last test tenant and removes its row at the end."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session

    from core_service.notifications_and_audit.email_notification_delivery import EmailNotificationKind, QueuedEmailNotification
    from core_service.repositories.notifications_and_audit.email_notification_delivery_repository import (
        SqlAlchemyEmailNotificationDeliveryRepository,
    )

    engine = create_engine(provisioned_tenant_database_urls[-1])
    queued = QueuedEmailNotification(
        uuid4(), None, EmailNotificationKind.COMPLAINT_STATUS_TRANSITION_FOR_CUSTOMER,
        "customer@example.test", "subject", "<p>body</p>", datetime.now(UTC) - timedelta(minutes=1),
    )
    try:
        with Session(engine) as session, session.begin():
            SqlAlchemyEmailNotificationDeliveryRepository(session).queue_email_notification(queued)

        with Session(engine) as first_relay, Session(engine) as second_relay:
            now = datetime.now(UTC)
            claimed = SqlAlchemyEmailNotificationDeliveryRepository(first_relay).claim_next_due_delivery(now)
            claimed_meanwhile = SqlAlchemyEmailNotificationDeliveryRepository(second_relay).claim_next_due_delivery(now)
            assert claimed is not None and claimed.email_notification_delivery_id == queued.email_notification_delivery_id
            assert claimed_meanwhile is None  # locked by the first relay: skipped, not sent twice
            first_relay.rollback()
            second_relay.rollback()
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM email_notification_deliveries WHERE email_notification_delivery_id = :id"),
                {"id": queued.email_notification_delivery_id},
            )
        engine.dispose()
