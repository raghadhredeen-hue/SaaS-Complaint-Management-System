"""The welcome email of a new customer (FR-38): at the registered address, in its language, in the organization's name."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.authentication.authentication_domain_events import CustomerRegistered
from core_service.authentication.user_accounts.user_account import InterfaceLanguage
from core_service.email_delivery.email_template_rendering import EmailTemplateRendering
from core_service.notifications_and_audit.email_notification_delivery import EmailNotificationKind
from core_service.notifications_and_audit.notification_email_composition import (
    NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY,
    CustomerRegistrationEmailNotifier,
    NotificationEmailQueuing,
)
from core_service.tests.in_memory_repositories.in_memory_email_notification_delivery_repository import (
    InMemoryEmailNotificationDeliveryRepository,
)

PORTAL = "https://north-telecom.example/my-complaints"
NAMES = {"ar": "نورث تيليكوم", "en": "North Telecom"}


@pytest.mark.parametrize(
    ("language", "subject", "words"),
    [(InterfaceLanguage.ARABIC, "أهلًا بك في نورث تيليكوم", "نسيت كلمة المرور؟"),
     (InterfaceLanguage.ENGLISH, "Welcome to North Telecom", "Forgot your password?")],
    ids=["arabic", "english"],
)
def test_the_registered_address_is_welcomed_in_its_language(language, subject, words) -> None:
    outbox = InMemoryEmailNotificationDeliveryRepository()
    queuing = NotificationEmailQueuing(outbox, EmailTemplateRendering([NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY]),
                                       lambda: datetime(2026, 11, 21, 10, 0, tzinfo=UTC))

    CustomerRegistrationEmailNotifier(queuing, NAMES.__getitem__, PORTAL).welcome_registered_customer(
        CustomerRegistered(uuid4(), "sara@north.test", "سارة <b>", language)
    )

    [stored] = outbox.deliveries.values()
    queued = stored.queued
    assert (queued.email_notification_kind, queued.complaint_id, queued.recipient_address, queued.email_subject) == (
        EmailNotificationKind.CUSTOMER_REGISTERED, None, "sara@north.test", subject
    )
    assert f'href="{PORTAL}"' in queued.html_body
    assert words in queued.html_body and "sara@north.test" in queued.html_body
    assert "سارة &lt;b&gt;" in queued.html_body  # the name the customer typed cannot inject HTML


@pytest.mark.parametrize("logo_url", ["https://north-telecom.example/api/v1/public/tenants/north-telecom/logos/1", None])
def test_the_organization_s_logo_heads_its_emails_once_it_has_one(logo_url) -> None:
    outbox = InMemoryEmailNotificationDeliveryRepository()
    queuing = NotificationEmailQueuing(
        outbox, EmailTemplateRendering([NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY]), tenant_logo_url=lambda: logo_url
    )

    CustomerRegistrationEmailNotifier(queuing, NAMES.__getitem__, PORTAL).welcome_registered_customer(
        CustomerRegistered(uuid4(), "sara@north.test", "سارة", InterfaceLanguage.ARABIC)
    )

    [stored] = outbox.deliveries.values()
    assert ("<img" in stored.queued.html_body) == (logo_url is not None)
    if logo_url:
        assert f'src="{logo_url}"' in stored.queued.html_body
