"""One notification email and its delivery (FR-22): the row of the email outbox, independent of any database.

The email is written as `pending` in the transaction of the change that causes
it (Transactional Outbox). `EmailNotificationDeliveryRelay` sends it later, from
a separate process, and records the outcome. So:
- a change that is rolled back leaves no email behind;
- a change that is committed is never left without its email, even when the
  SMTP server is down at that moment: the email waits and is retried;
- the table also answers "was the customer notified, when, after how many attempts".

Delivery is at least once: if the process stops after sending and before
recording `sent`, the email is sent again.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

MAXIMUM_RECIPIENT_ADDRESS_LENGTH = 320
MAXIMUM_EMAIL_NOTIFICATION_KIND_LENGTH = 80


class EmailNotificationDeliveryStatus(StrEnum):
    PENDING = "pending"  # waiting for its first attempt, or for a retry
    SENT = "sent"
    FAILED = "failed"    # every attempt failed; it is not retried any more


class EmailNotificationKind(StrEnum):
    """Which rule caused the email. Each value has its templates in `email_templates/<language>/`."""

    COMPLAINT_SUBMITTED_FOR_CUSTOMER = "complaint_submitted_for_customer"
    COMPLAINT_SUBMITTED_FOR_TENANT_ADMIN = "complaint_submitted_for_tenant_admin"
    COMPLAINT_STATUS_TRANSITION_FOR_CUSTOMER = "complaint_status_transition_for_customer"
    PASSWORD_RESET_LINK = "password_reset_link"  # FR-27: names no complaint
    CUSTOMER_REGISTERED = "customer_registered"  # FR-38: names no complaint
    EMPLOYEE_ACCOUNT_INVITATION = "employee_account_invitation"  # FR-06: names no complaint
    TENANT_ADMIN_ACCOUNT_INVITATION = "tenant_admin_account_invitation"  # FR-01: names no complaint
    TENANT_REGISTRATION_APPROVED = "tenant_registration_approved"  # FR-01: names no complaint
    PLAN_LIMIT_REACHED_FOR_TENANT_ADMIN = "plan_limit_reached_for_tenant_admin"  # D11, R3: once a month
    TENANT_REGISTRATION_REJECTED = "tenant_registration_rejected"  # step 7b: the platform's own outbox
    COMPLAINT_ASSIGNED_TO_EMPLOYEE = "complaint_assigned_to_employee"  # FR-22, FR-17
    COMPLAINT_ESCALATED_TO_TENANT_ADMIN = "complaint_escalated_to_tenant_admin"  # FR-22, FR-39


@dataclass(frozen=True, slots=True)
class QueuedEmailNotification:
    """What a notification rule puts in the outbox."""

    email_notification_delivery_id: UUID
    complaint_id: UUID | None
    email_notification_kind: EmailNotificationKind
    recipient_address: str
    email_subject: str
    html_body: str
    queued_at: datetime


@dataclass(frozen=True, slots=True)
class EmailNotificationDelivery:
    """A queued email as the relay reads it."""

    email_notification_delivery_id: UUID
    recipient_address: str
    email_subject: str
    html_body: str
    attempt_count: int
