"""The email of a new employee (FR-06): the link to set their first password, valid 72 hours, in their language,
in the organization's name."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.authentication.authentication_domain_events import EmployeeAccountCreated
from core_service.authentication.user_accounts.user_account import InterfaceLanguage
from core_service.email_delivery.email_template_rendering import EmailTemplateRendering
from core_service.notifications_and_audit.email_notification_delivery import EmailNotificationKind
from core_service.notifications_and_audit.notification_email_composition import (
    NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY,
    EmployeeInvitationEmailNotifier,
    NotificationEmailQueuing,
)
from core_service.tests.in_memory_repositories.in_memory_email_notification_delivery_repository import (
    InMemoryEmailNotificationDeliveryRepository,
)

LINK = "https://north.example/password-reset/confirm?tenant=north&token=abc&welcome=1"
NAMES = {"ar": "نورث تيليكوم", "en": "North Telecom"}


@pytest.mark.parametrize(
    ("language", "subject", "words"),
    [(InterfaceLanguage.ARABIC, "عيّن كلمة مرورك في نورث تيليكوم", ("عيّن كلمة مرورك", "72 ساعة", "نسيت كلمة المرور؟")),
     (InterfaceLanguage.ENGLISH, "Set your password for North Telecom", ("Set your password", "72 hours", "Forgot your password?"))],
    ids=["arabic", "english"],
)
def test_the_new_employee_gets_the_link_in_their_language(language, subject, words) -> None:
    outbox = InMemoryEmailNotificationDeliveryRepository()
    queuing = NotificationEmailQueuing(outbox, EmailTemplateRendering([NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY]),
                                       lambda: datetime(2026, 11, 23, 10, 0, tzinfo=UTC))

    EmployeeInvitationEmailNotifier(queuing, NAMES.__getitem__).send_employee_invitation(
        EmployeeAccountCreated(uuid4(), "sara@north.test", "سارة <b>", uuid4(), uuid4(), language, uuid4(), LINK, 72)
    )

    [stored] = outbox.deliveries.values()
    queued = stored.queued
    assert (queued.email_notification_kind, queued.complaint_id, queued.recipient_address, queued.email_subject) == (
        EmailNotificationKind.EMPLOYEE_ACCOUNT_INVITATION, None, "sara@north.test", subject
    )
    assert 'href="https://north.example/password-reset/confirm?tenant=north&amp;token=abc&amp;welcome=1"' in queued.html_body
    assert all(word in queued.html_body for word in words) and NAMES[language.value] in queued.html_body
    assert "سارة &lt;b&gt;" in queued.html_body  # the name the tenant admin typed cannot inject HTML
