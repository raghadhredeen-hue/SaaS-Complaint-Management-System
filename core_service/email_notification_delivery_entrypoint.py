"""Separate process: the email outbox relay. Sends the queued notification emails of every tenant (FR-22).

Run once (from cron, every minute): `python -m core_service.email_notification_delivery_entrypoint`,
or keep it running: `... --repeat-every-seconds 15`. Needs SMTP_HOST; without it
nothing is sent and the emails stay `pending` in each tenant's
`email_notification_deliveries` until it is set.

The platform's own outbox (the email to a rejected registration, step 7b) is sent first, from the
directory database; a failure there does not stop the tenants' emails, nor the reverse.

Each delivery is its own unit of work (claim, send, record, commit). A tenant
gets at most `MAXIMUM_DELIVERIES_PER_TENANT_PER_PASS` attempts per pass, so one
busy tenant does not delay the others, and a failure in one tenant does not
stop the others.
"""

import argparse
import logging
import time

from core_service.application_settings import ApplicationSettings
from core_service.background_process_runtime import BackgroundProcessRuntime
from core_service.email_delivery.email_sender_protocol import EmailSender
from core_service.email_delivery.smtp_email_sender import SmtpEmailSender
from core_service.notifications_and_audit.email_notification_delivery_relay import EmailNotificationDeliveryRelay
from core_service.repositories.directory_db.directory_database_tables import PlatformEmailNotificationDeliveryRow
from core_service.repositories.notifications_and_audit.email_notification_delivery_repository import (
    SqlAlchemyEmailNotificationDeliveryRepository,
)

logger = logging.getLogger(__name__)

MAXIMUM_DELIVERIES_PER_TENANT_PER_PASS = 50


def smtp_email_sender_for(settings: ApplicationSettings) -> EmailSender:
    if not settings.smtp_host:
        raise SystemExit("SMTP_HOST is required to send the queued emails; until it is set they stay pending.")
    return SmtpEmailSender(
        settings.smtp_host, settings.smtp_port, settings.email_sender_address,
        settings.smtp_username, settings.smtp_password,
    )


def send_due_platform_email_notifications(
    runtime: BackgroundProcessRuntime,
    email_sender: EmailSender,
    maximum_deliveries: int = MAXIMUM_DELIVERIES_PER_TENANT_PER_PASS,
) -> int:
    """The platform's outbox in the directory database. Returns the number of attempts; a failure is logged."""
    attempts = 0
    try:
        while attempts < maximum_deliveries:
            with runtime.directory_session_factory() as session, session.begin():
                relay = EmailNotificationDeliveryRelay(
                    SqlAlchemyEmailNotificationDeliveryRepository(session, PlatformEmailNotificationDeliveryRow), email_sender
                )
                if not relay.send_next_due_delivery():
                    break
            attempts += 1
    except Exception:
        logger.exception("Email relay failed for the platform outbox.")
    return attempts


def send_due_email_notifications_of_every_tenant(
    runtime: BackgroundProcessRuntime,
    email_sender: EmailSender,
    maximum_deliveries_per_tenant: int = MAXIMUM_DELIVERIES_PER_TENANT_PER_PASS,
) -> dict[str, int]:
    """Returns the number of delivery attempts (sent or failed) made in each tenant."""
    attempts_by_tenant: dict[str, int] = {}
    for tenant in runtime.active_tenants():
        attempts = 0
        try:
            while attempts < maximum_deliveries_per_tenant:
                with runtime.unit_of_work_for(tenant) as unit:
                    relay = EmailNotificationDeliveryRelay(
                        SqlAlchemyEmailNotificationDeliveryRepository(unit.session), email_sender
                    )
                    if not relay.send_next_due_delivery():
                        break
                attempts += 1
        except Exception:
            logger.exception("Email relay failed for tenant %s.", tenant.tenant_slug)
        attempts_by_tenant[tenant.tenant_slug] = attempts
    return attempts_by_tenant


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat-every-seconds", type=int, default=0, help="keep running; 0 runs one pass")
    arguments = parser.parse_args()
    settings = ApplicationSettings.from_environment()
    email_sender = smtp_email_sender_for(settings)
    runtime = BackgroundProcessRuntime.from_settings(settings)
    while True:
        platform_attempts = send_due_platform_email_notifications(runtime, email_sender)
        if platform_attempts:
            logger.info("platform: %d email delivery attempt(s).", platform_attempts)
        for tenant_slug, attempts in send_due_email_notifications_of_every_tenant(runtime, email_sender).items():
            if attempts:
                logger.info("%s: %d email delivery attempt(s).", tenant_slug, attempts)
        if arguments.repeat_every_seconds <= 0:
            break
        time.sleep(arguments.repeat_every_seconds)


if __name__ == "__main__":
    main()
