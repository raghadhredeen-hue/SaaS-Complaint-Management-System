"""The one list of who reacts to which domain event (OCP: a new reaction is one line here).

Called for every unit of work by `application_factory.py` and by the processes
without HTTP, with the reactions built for that unit of work:
- the audit log of employee accounts (FR-06) and of the organization's profile and look (FR-08, FR-04), and the
  email outbox react in the transaction;
- deleting a replaced logo's file waits for the commit.

Sprint 2 (platform administration and tenant setup): the account reactions of Sprint 1 and the deletion of replaced
logo files. The complaint reactions (emails, audit, due dates, reopening, publishing to the AI Microservice, form
answers, attachment file deletion) return with Sprints 3 to 6.
"""

from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventSubscriptions
from core_service.notifications_and_audit.audit_log_recording import AuditLogRecorder, subscribe_audit_log_recording
from core_service.notifications_and_audit.notification_rules import (
    CustomerRegistrationNotifier,
    EmployeeInvitationNotifier,
    PasswordResetLinkNotifier,
    TenantAdminInvitationNotifier,
    TenantApprovalNotifier,
    subscribe_accounts_to_password_reset_links,
    subscribe_new_employees_to_invitation_email,
    subscribe_new_tenant_admins_to_invitation_email,
    subscribe_registered_customers_to_welcome_email,
    subscribe_tenant_admins_to_approval_email,
)
from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileStorage
from core_service.tenant_setup.tenant_branding_management import subscribe_replaced_logo_files_deletion


def register_every_domain_event_subscriber(
    subscriptions: DomainEventSubscriptions,
    *,
    password_reset_link_notifier: PasswordResetLinkNotifier,
    customer_registration_notifier: CustomerRegistrationNotifier,
    employee_invitation_notifier: EmployeeInvitationNotifier,
    tenant_admin_invitation_notifier: TenantAdminInvitationNotifier,
    tenant_approval_notifier: TenantApprovalNotifier,
    audit_log_recorder: AuditLogRecorder,
    tenant_file_storage: TenantFileStorage,
) -> DomainEventSubscriptions:
    subscribe_accounts_to_password_reset_links(subscriptions, password_reset_link_notifier)
    subscribe_registered_customers_to_welcome_email(subscriptions, customer_registration_notifier)
    subscribe_new_employees_to_invitation_email(subscriptions, employee_invitation_notifier)
    subscribe_new_tenant_admins_to_invitation_email(subscriptions, tenant_admin_invitation_notifier)
    subscribe_tenant_admins_to_approval_email(subscriptions, tenant_approval_notifier)
    subscribe_audit_log_recording(subscriptions, audit_log_recorder)
    subscribe_replaced_logo_files_deletion(subscriptions, tenant_file_storage)
    return subscriptions
