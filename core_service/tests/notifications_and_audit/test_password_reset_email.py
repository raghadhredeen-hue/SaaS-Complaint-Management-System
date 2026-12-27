"""The password reset email (FR-27): in the account's language, with its one-time link, queued in the outbox for no complaint."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.authentication.authentication_domain_events import PasswordResetRequested
from core_service.authentication.user_accounts.user_account import InterfaceLanguage
from core_service.email_delivery.email_template_rendering import EmailTemplateRendering
from core_service.notifications_and_audit.email_notification_delivery import EmailNotificationKind
from core_service.notifications_and_audit.notification_email_composition import (
    NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY,
    NotificationEmailQueuing,
    PasswordResetEmailNotifier,
)
from core_service.tests.in_memory_repositories.in_memory_email_notification_delivery_repository import (
    InMemoryEmailNotificationDeliveryRepository,
)

LINK = "https://north-telecom.example/password-reset/confirm?tenant=north-telecom&token=abc.def.ghi"


@pytest.mark.parametrize(
    ("language", "subject", "words"),
    [(InterfaceLanguage.ARABIC, "إعادة تعيين كلمة المرور", "30 دقيقة"), (InterfaceLanguage.ENGLISH, "Reset your password", "30 minutes")],
    ids=["arabic", "english"],
)
def test_the_link_is_emailed_in_the_account_language(language, subject, words) -> None:
    outbox = InMemoryEmailNotificationDeliveryRepository()
    queuing = NotificationEmailQueuing(outbox, EmailTemplateRendering([NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY]),
                                       lambda: datetime(2026, 11, 19, 18, 0, tzinfo=UTC))

    PasswordResetEmailNotifier(queuing).send_password_reset_link(
        PasswordResetRequested(uuid4(), "customer@north.test", "سارة", language, LINK, 30)
    )

    [stored] = outbox.deliveries.values()
    queued = stored.queued
    assert (queued.email_notification_kind, queued.complaint_id, queued.recipient_address, queued.email_subject) == (
        EmailNotificationKind.PASSWORD_RESET_LINK, None, "customer@north.test", subject
    )
    assert f'href="{LINK}"' in queued.html_body.replace("&amp;", "&")
    assert words in queued.html_body
