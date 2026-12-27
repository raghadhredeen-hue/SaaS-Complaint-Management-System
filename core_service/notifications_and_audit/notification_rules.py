"""Who is notified, and when (FR-22). The system fires every notification itself, from the complaint's domain events.

- A new complaint (`ComplaintSubmitted`): the customer gets a confirmation and
  every active tenant admin gets a "new complaint" email.
- A real status change (`ComplaintStatusTransitionRecorded`): the customer is
  told the new status. The registration row (no previous status) sends nothing
  here: the submission rule above already confirmed the complaint.
- A forgotten password (`PasswordResetRequested`, FR-27): the account gets its
  one-time reset link.
- A customer created their own account (`CustomerRegistered`, FR-38): the
  registered address gets a welcome email, so its owner knows of the account.
- The tenant admin created an employee (`EmployeeAccountCreated`, FR-06): the
  employee gets the link to set their first password.
- The super admin created a tenant (`TenantAdminAccountInvited`, FR-01): its first
  tenant admin gets the link to set their password.
- The super admin approved a tenant that registered itself (`TenantRegistrationApproved`,
  FR-01): its tenant admins are told they can log in.

Each rule runs **in the transaction** of the change and only queues the emails
in the outbox (`email_notification_deliveries`, Transactional Outbox): they are
saved with the change or not at all, and `EmailNotificationDeliveryRelay` sends
them after the commit, retrying while the SMTP server is unreachable.
Composing the emails belongs to `notification_email_composition.py`; these
rules only decide that they happen.
"""

from typing import Protocol

from core_service.authentication.authentication_domain_events import (
    CustomerRegistered,
    EmployeeAccountCreated,
    PasswordResetRequested,
)
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventSubscriptions
from core_service.platform_administration.platform_administration_domain_events import (
    TenantAdminAccountInvited,
    TenantRegistrationApproved,
)


class PasswordResetLinkNotifier(Protocol):
    def send_password_reset_link(self, requested: PasswordResetRequested) -> None: ...


class CustomerRegistrationNotifier(Protocol):
    def welcome_registered_customer(self, registered: CustomerRegistered) -> None: ...


class EmployeeInvitationNotifier(Protocol):
    def send_employee_invitation(self, created: EmployeeAccountCreated) -> None: ...


class TenantAdminInvitationNotifier(Protocol):
    def send_tenant_admin_invitation(self, invited: TenantAdminAccountInvited) -> None: ...


class TenantApprovalNotifier(Protocol):
    def notify_tenant_admins_of_approval(self, approved: TenantRegistrationApproved) -> None: ...


def subscribe_accounts_to_password_reset_links(
    subscriptions: DomainEventSubscriptions, password_reset_link_notifier: PasswordResetLinkNotifier
) -> None:
    subscriptions.subscribe_in_transaction(PasswordResetRequested, password_reset_link_notifier.send_password_reset_link)


def subscribe_registered_customers_to_welcome_email(
    subscriptions: DomainEventSubscriptions, customer_registration_notifier: CustomerRegistrationNotifier
) -> None:
    subscriptions.subscribe_in_transaction(CustomerRegistered, customer_registration_notifier.welcome_registered_customer)


def subscribe_new_employees_to_invitation_email(
    subscriptions: DomainEventSubscriptions, employee_invitation_notifier: EmployeeInvitationNotifier
) -> None:
    subscriptions.subscribe_in_transaction(EmployeeAccountCreated, employee_invitation_notifier.send_employee_invitation)


def subscribe_new_tenant_admins_to_invitation_email(
    subscriptions: DomainEventSubscriptions, tenant_admin_invitation_notifier: TenantAdminInvitationNotifier
) -> None:
    subscriptions.subscribe_in_transaction(TenantAdminAccountInvited, tenant_admin_invitation_notifier.send_tenant_admin_invitation)


def subscribe_tenant_admins_to_approval_email(
    subscriptions: DomainEventSubscriptions, tenant_approval_notifier: TenantApprovalNotifier
) -> None:
    subscriptions.subscribe_in_transaction(TenantRegistrationApproved, tenant_approval_notifier.notify_tenant_admins_of_approval)
