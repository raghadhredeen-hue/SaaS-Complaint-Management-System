"""The one list of who reacts to which domain event (OCP: a new reaction is one line here).

Called for every unit of work by `application_factory.py` and by the processes
without HTTP, with the reactions built for that unit of work:
- the audit log of employee accounts (FR-06), of the organization's profile and look (FR-08, FR-04), of a
  complaint's files (FR-30) and of its department and priority level (FR-14), and the email outbox react in the
  transaction;
- the due date follows each priority level assigned (FR-34), and a complaint reopened while assigned to an
  employee who is no longer active loses that employee, in the transaction;
- publishing a complaint to the AI Microservice, storing its form answers in the Document Database (FR-09), and
  deleting the file of a removed attachment or a replaced logo, react after the commit.

Sprint 5 (complaint handling): the reactions of Sprints 1 to 4, due dates and reopening. The complaints' emails and
the other complaint audit entries return with Sprint 6.
"""

from message_broker import IntegrationEventPublisher

from core_service.complaint_api.complaint_attachment_management import subscribe_removed_attachment_files_deletion
from core_service.complaint_lifecycle.complaint_due_date_management import (
    ComplaintDueDateManagement,
    subscribe_due_dates_to_priority_levels,
)
from core_service.complaint_lifecycle.reopened_complaint_unassignment import (
    ReopenedComplaintUnassignment,
    subscribe_reopened_complaint_unassignment,
)
from core_service.dynamic_form_engine.complaint_form_answers_storage import subscribe_complaint_form_answers_storage
from core_service.event_publisher_consumer.analysis_request_publishing import subscribe_analysis_request_publishing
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
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintFormAnswersWriter,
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
    integration_event_publisher: IntegrationEventPublisher,
    tenant_file_storage: TenantFileStorage,
    complaint_due_date_management: ComplaintDueDateManagement,
    reopened_complaint_unassignment: ReopenedComplaintUnassignment,
    complaint_form_answers_writer: ComplaintFormAnswersWriter | None = None,
) -> DomainEventSubscriptions:
    subscribe_accounts_to_password_reset_links(subscriptions, password_reset_link_notifier)
    subscribe_registered_customers_to_welcome_email(subscriptions, customer_registration_notifier)
    subscribe_new_employees_to_invitation_email(subscriptions, employee_invitation_notifier)
    subscribe_new_tenant_admins_to_invitation_email(subscriptions, tenant_admin_invitation_notifier)
    subscribe_tenant_admins_to_approval_email(subscriptions, tenant_approval_notifier)
    subscribe_audit_log_recording(subscriptions, audit_log_recorder)
    subscribe_analysis_request_publishing(subscriptions, integration_event_publisher)
    subscribe_removed_attachment_files_deletion(subscriptions, tenant_file_storage)
    subscribe_replaced_logo_files_deletion(subscriptions, tenant_file_storage)
    subscribe_due_dates_to_priority_levels(subscriptions, complaint_due_date_management)
    subscribe_reopened_complaint_unassignment(subscriptions, reopened_complaint_unassignment)
    if complaint_form_answers_writer is not None:
        subscribe_complaint_form_answers_storage(subscriptions, complaint_form_answers_writer)
    return subscriptions
