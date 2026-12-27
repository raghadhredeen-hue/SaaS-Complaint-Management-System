"""Composes the notification emails and queues them in the outbox (FR-22).

- `ComplaintSubmissionEmailNotifier`: a new complaint. The customer gets a
  confirmation with the reference number; every active tenant admin gets a
  "new complaint" email, since the tenant admin is the one who assigns it.
- `ComplaintStatusTransitionEmailNotifier`: the customer is told the new status.
- `PasswordResetEmailNotifier`: an account that forgot its password gets its
  one-time reset link (FR-27).
- `CustomerRegistrationEmailNotifier`: a customer who created their account is
  welcomed at the address they registered with, in the organization's name (FR-38).
- `EmployeeInvitationEmailNotifier`: a new employee gets the link to set their
  first password, in the organization's name (FR-06).
- `TenantAdminInvitationEmailNotifier`: the first tenant admin of a tenant the super
  admin created gets the link to set their password (FR-01).
- `MonthlyComplaintLimitEmailNotifier`: the tenant admins, once a month, when the plan's monthly
  complaint limit is reached (D11, R3); new complaints are refused until the next month.
- `TenantApprovalEmailNotifier`: when the super admin approves a tenant that registered
  itself, its tenant admins are told they can log in (FR-01).

They run inside the transaction of the change (see `notification_rules.py`),
write each email in its reader's language, with a link to the complaint, and
never talk to the SMTP server: `EmailNotificationDeliveryRelay` sends the
queued emails after the commit.

Sprint 1 (account management): the account emails only (password reset, a registered customer, invitations,
an organization's approval). The complaint emails and the monthly limit email return with the notifications (FR-22, Sprint 6).
"""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from core_service.authentication.authentication_domain_events import (
    CustomerRegistered,
    EmployeeAccountCreated,
    PasswordResetRequested,
)
from core_service.email_delivery.email_template_rendering import EmailTemplateRendering
from core_service.notifications_and_audit.email_notification_delivery import (
    EmailNotificationKind,
    QueuedEmailNotification,
)
from core_service.platform_administration.platform_administration_domain_events import (
    TenantAdminAccountInvited,
    TenantRegistrationApproved,
)
from core_service.repositories.authentication.user_account_repository_protocols import (
    TenantAdminAccountReader,
)
from core_service.repositories.notifications_and_audit.email_notification_delivery_repository_protocols import (
    EmailNotificationQueue,
)

NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY = Path(__file__).parent / "email_templates"
_EMAIL_SUBJECTS: dict[EmailNotificationKind, dict[str, str]] = {
    EmailNotificationKind.PASSWORD_RESET_LINK: {
        "ar": "إعادة تعيين كلمة المرور",
        "en": "Reset your password",
    },
    EmailNotificationKind.CUSTOMER_REGISTERED: {
        "ar": "أهلًا بك في {organization_name}",
        "en": "Welcome to {organization_name}",
    },
    EmailNotificationKind.EMPLOYEE_ACCOUNT_INVITATION: {
        "ar": "عيّن كلمة مرورك في {organization_name}",
        "en": "Set your password for {organization_name}",
    },
    EmailNotificationKind.TENANT_ADMIN_ACCOUNT_INVITATION: {
        "ar": "جهتك {organization_name} جاهزة: عيّن كلمة مرورك",
        "en": "{organization_name} is ready: set your password",
    },
    EmailNotificationKind.TENANT_REGISTRATION_APPROVED: {
        "ar": "فُعّلت جهتك {organization_name}",
        "en": "{organization_name} is now active",
    },
    EmailNotificationKind.TENANT_REGISTRATION_REJECTED: {
        "ar": "لم يُقبل طلب تسجيل {organization_name}",
        "en": "{organization_name}'s registration was not accepted",
    },
}


def _utc_now() -> datetime:
    return datetime.now(UTC)


class NotificationEmailQueuing:
    """Renders one email from its kind's template, in one language, and queues it. Shared by the notifiers (DRY)."""

    def __init__(
        self,
        email_notification_queue: EmailNotificationQueue,
        email_template_rendering: EmailTemplateRendering,
        current_time: Callable[[], datetime] = _utc_now,
        tenant_logo_url: Callable[[], str | None] = lambda: None,
    ) -> None:
        """`tenant_logo_url`: the organization's logo, as an address the email client can fetch (FR-04); None shows none."""
        self._email_notification_queue = email_notification_queue
        self._email_template_rendering = email_template_rendering
        self._current_time = current_time
        self._tenant_logo_url = tenant_logo_url

    def queue_email(
        self,
        kind: EmailNotificationKind,
        language: str,
        recipient_address: str,
        *,
        complaint_id: UUID | None,
        **template_variables: object,
    ) -> None:
        """The template variables also fill the subject (a complaint's `reference_number`, for instance)."""
        html_body = self._email_template_rendering.render_email(
            f"{language}/{kind.value}.html", language=language, tenant_logo_url=self._tenant_logo_url(), **template_variables
        )
        self._email_notification_queue.queue_email_notification(
            QueuedEmailNotification(
                email_notification_delivery_id=uuid4(),
                complaint_id=complaint_id,
                email_notification_kind=kind,
                recipient_address=recipient_address,
                email_subject=_EMAIL_SUBJECTS[kind][language].format(**template_variables),
                html_body=html_body,
                queued_at=self._current_time(),
            )
        )


class PasswordResetEmailNotifier:
    def __init__(self, notification_email_queuing: NotificationEmailQueuing) -> None:
        self._queuing = notification_email_queuing

    def send_password_reset_link(self, requested: PasswordResetRequested) -> None:
        self._queuing.queue_email(
            EmailNotificationKind.PASSWORD_RESET_LINK, requested.preferred_language.value, requested.email,
            complaint_id=None,
            account_display_name=requested.display_name,
            password_reset_url=requested.password_reset_url,
            link_lifetime_minutes=requested.link_lifetime_minutes,
        )


class CustomerRegistrationEmailNotifier:
    def __init__(
        self,
        notification_email_queuing: NotificationEmailQueuing,
        organization_name_in: Callable[[str], str],
        customer_portal_url: str,
    ) -> None:
        """`organization_name_in(language)` is called only when an email is composed, so it may read the profile."""
        self._queuing = notification_email_queuing
        self._organization_name_in = organization_name_in
        self._customer_portal_url = customer_portal_url

    def welcome_registered_customer(self, registered: CustomerRegistered) -> None:
        language = registered.preferred_language.value
        self._queuing.queue_email(
            EmailNotificationKind.CUSTOMER_REGISTERED, language, registered.email,
            complaint_id=None,
            customer_display_name=registered.display_name,
            customer_email=registered.email,
            organization_name=self._organization_name_in(language),
            customer_portal_url=self._customer_portal_url,
        )


class EmployeeInvitationEmailNotifier:
    def __init__(self, notification_email_queuing: NotificationEmailQueuing, organization_name_in: Callable[[str], str]) -> None:
        """`organization_name_in(language)` is called only when an email is composed, so it may read the profile."""
        self._queuing = notification_email_queuing
        self._organization_name_in = organization_name_in

    def send_employee_invitation(self, created: EmployeeAccountCreated) -> None:
        language = created.preferred_language.value
        self._queuing.queue_email(
            EmailNotificationKind.EMPLOYEE_ACCOUNT_INVITATION, language, created.email,
            complaint_id=None,
            employee_display_name=created.display_name,
            employee_email=created.email,
            organization_name=self._organization_name_in(language),
            set_password_url=created.set_password_url,
            link_lifetime_hours=created.link_lifetime_hours,
        )


class TenantAdminInvitationEmailNotifier:
    def __init__(
        self, notification_email_queuing: NotificationEmailQueuing, organization_name_in: Callable[[str], str], tenant_slug: str
    ) -> None:
        self._queuing = notification_email_queuing
        self._organization_name_in = organization_name_in
        self._tenant_slug = tenant_slug

    def send_tenant_admin_invitation(self, invited: TenantAdminAccountInvited) -> None:
        language = invited.preferred_language.value
        self._queuing.queue_email(
            EmailNotificationKind.TENANT_ADMIN_ACCOUNT_INVITATION, language, invited.email,
            complaint_id=None,
            tenant_admin_display_name=invited.display_name,
            tenant_admin_email=invited.email,
            organization_name=self._organization_name_in(language),
            tenant_slug=self._tenant_slug,
            set_password_url=invited.set_password_url,
            link_lifetime_hours=invited.link_lifetime_hours,
        )


class TenantApprovalEmailNotifier:
    def __init__(
        self,
        tenant_admin_account_reader: TenantAdminAccountReader,
        notification_email_queuing: NotificationEmailQueuing,
        organization_name_in: Callable[[str], str],
        tenant_slug: str,
        login_url: str,
    ) -> None:
        self._tenant_admin_account_reader = tenant_admin_account_reader
        self._queuing = notification_email_queuing
        self._organization_name_in = organization_name_in
        self._tenant_slug = tenant_slug
        self._login_url = login_url

    def notify_tenant_admins_of_approval(self, _approved: TenantRegistrationApproved) -> None:
        for tenant_admin in self._tenant_admin_account_reader.list_active_tenant_admin_accounts():
            language = tenant_admin.preferred_language.value
            self._queuing.queue_email(
                EmailNotificationKind.TENANT_REGISTRATION_APPROVED, language, tenant_admin.email,
                complaint_id=None,
                tenant_admin_display_name=tenant_admin.display_name,
                organization_name=self._organization_name_in(language),
                tenant_slug=self._tenant_slug,
                login_url=self._login_url,
            )
