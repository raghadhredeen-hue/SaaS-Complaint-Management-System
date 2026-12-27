"""Domain events of tenant account management (FR-01), dispatched in the new or approved tenant's own unit of work.

Their reactions are emails, queued in that tenant's outbox (`notification_rules.py`).
"""

from dataclasses import dataclass
from uuid import UUID

from core_service.authentication.user_accounts.user_account import InterfaceLanguage


@dataclass(frozen=True, slots=True)
class TenantAdminAccountInvited:
    """The super admin created a tenant with its first tenant admin, who is emailed a link to set their password.

    The link holds a one-time token: nothing records it besides the email.
    """

    tenant_admin_account_id: UUID
    email: str
    display_name: str
    preferred_language: InterfaceLanguage
    set_password_url: str
    link_lifetime_hours: int


@dataclass(frozen=True, slots=True)
class TenantRegistrationApproved:
    """The super admin approved a tenant that registered itself: its tenant admins are told they can log in."""

    tenant_id: UUID
