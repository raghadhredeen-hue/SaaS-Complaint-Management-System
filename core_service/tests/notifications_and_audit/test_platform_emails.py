"""The emails of tenant account management (FR-01), in the tenant admin's language and the organization's name:
the first tenant admin's "set your password" link, and the approval of a tenant that registered itself."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.authentication.account_type import AccountType
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
from core_service.email_delivery.email_template_rendering import EmailTemplateRendering
from core_service.notifications_and_audit.email_notification_delivery import EmailNotificationKind
from core_service.notifications_and_audit.notification_email_composition import (
    NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY,
    NotificationEmailQueuing,
    TenantAdminInvitationEmailNotifier,
    TenantApprovalEmailNotifier,
)
from core_service.platform_administration.platform_administration_domain_events import (
    TenantAdminAccountInvited,
    TenantRegistrationApproved,
)
from core_service.tests.in_memory_repositories.in_memory_email_notification_delivery_repository import (
    InMemoryEmailNotificationDeliveryRepository,
)
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryUserAccountRepository,
)

NAMES = {"ar": "مستشفى الأمل", "en": "Al Amal Hospital"}
LINK = "https://al-amal-hospital.example/password-reset/confirm?tenant=al-amal-hospital&token=abc&welcome=1"
LOGIN = "https://al-amal-hospital.example/login?tenant=al-amal-hospital"


def _queuing(outbox) -> NotificationEmailQueuing:
    return NotificationEmailQueuing(outbox, EmailTemplateRendering([NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY]),
                                    lambda: datetime(2026, 11, 23, 10, 0, tzinfo=UTC))


@pytest.mark.parametrize(
    ("language", "subject", "words"),
    [(InterfaceLanguage.ARABIC, "جهتك مستشفى الأمل جاهزة: عيّن كلمة مرورك", ("عيّن كلمة مرورك", "72 ساعة", "al-amal-hospital")),
     (InterfaceLanguage.ENGLISH, "Al Amal Hospital is ready: set your password", ("Set your password", "72 hours", "al-amal-hospital"))],
    ids=["arabic", "english"],
)
def test_the_first_tenant_admin_gets_the_link_in_their_language(language, subject, words) -> None:
    outbox = InMemoryEmailNotificationDeliveryRepository()

    TenantAdminInvitationEmailNotifier(_queuing(outbox), NAMES.__getitem__, "al-amal-hospital").send_tenant_admin_invitation(
        TenantAdminAccountInvited(uuid4(), "sara@al-amal.example", "سارة <b>", language, LINK, 72)
    )

    [stored] = outbox.deliveries.values()
    queued = stored.queued
    assert (queued.email_notification_kind, queued.complaint_id, queued.recipient_address, queued.email_subject) == (
        EmailNotificationKind.TENANT_ADMIN_ACCOUNT_INVITATION, None, "sara@al-amal.example", subject
    )
    assert 'href="https://al-amal-hospital.example/password-reset/confirm?tenant=al-amal-hospital&amp;token=abc&amp;welcome=1"' in queued.html_body
    assert all(word in queued.html_body for word in words) and "سارة &lt;b&gt;" in queued.html_body


def test_on_approval_every_active_tenant_admin_is_told_in_their_language() -> None:
    outbox = InMemoryEmailNotificationDeliveryRepository()
    admins = InMemoryUserAccountRepository([
        UserAccount(uuid4(), "sara@al-amal.example", "سارة", AccountType.TENANT_ADMIN, InterfaceLanguage.ARABIC, True),
        UserAccount(uuid4(), "omar@al-amal.example", "Omar", AccountType.TENANT_ADMIN, InterfaceLanguage.ENGLISH, True),
        UserAccount(uuid4(), "old@al-amal.example", "Old", AccountType.TENANT_ADMIN, InterfaceLanguage.ENGLISH, False),
        UserAccount(uuid4(), "c@al-amal.example", "Customer", AccountType.CUSTOMER, InterfaceLanguage.ENGLISH, True),
    ])

    TenantApprovalEmailNotifier(admins, _queuing(outbox), NAMES.__getitem__, "al-amal-hospital", LOGIN).notify_tenant_admins_of_approval(
        TenantRegistrationApproved(uuid4())
    )

    queued = sorted((stored.queued for stored in outbox.deliveries.values()), key=lambda item: item.recipient_address)
    assert [(item.recipient_address, item.email_subject) for item in queued] == [
        ("omar@al-amal.example", "Al Amal Hospital is now active"),
        ("sara@al-amal.example", "فُعّلت جهتك مستشفى الأمل"),
    ]
    assert all('href="https://al-amal-hospital.example/login?tenant=al-amal-hospital"' in item.html_body for item in queued)
    assert all(item.email_notification_kind is EmailNotificationKind.TENANT_REGISTRATION_APPROVED for item in queued)
