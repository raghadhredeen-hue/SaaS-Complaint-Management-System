"""Domain events about accounts. They never leave Core Service."""

from collections.abc import Mapping
from dataclasses import dataclass
from uuid import UUID

from core_service.authentication.user_accounts.user_account import InterfaceLanguage


@dataclass(frozen=True, slots=True)
class PasswordResetRequested:
    """An active account asked for a password reset link (FR-27). The link is emailed to it (`notifications`).

    The link holds a one-time token, so the event is never stored or logged: only
    the email that carries it is written, to the outbox.
    """

    account_id: UUID
    email: str
    display_name: str
    preferred_language: InterfaceLanguage
    password_reset_url: str
    link_lifetime_minutes: int


@dataclass(frozen=True, slots=True)
class CustomerRegistered:
    """A customer created their own account (FR-38). They are told by email (`notifications`), at the address
    they registered with: if someone else used their address, the email tells them, and "Forgot your password?"
    gives them the account."""

    account_id: UUID
    email: str
    display_name: str
    preferred_language: InterfaceLanguage


@dataclass(frozen=True, slots=True)
class EmployeeAccountCreated:
    """The tenant admin created an employee account (FR-06).

    Two reactions, in the transaction of the creation: the audit log records the account's fields
    (`audit_log_recording.py`), and the new employee is emailed a link to set their first password
    (`notifications`). The link holds a one-time token: the audit entry never copies it.
    """

    employee_account_id: UUID
    email: str
    display_name: str
    department_id: UUID
    role_id: UUID
    preferred_language: InterfaceLanguage
    created_by_account_id: UUID
    set_password_url: str
    link_lifetime_hours: int

    def audited_values(self) -> dict[str, str]:
        """What the audit entry keeps: the account's fields, never the link."""
        return {
            "employee_account_id": str(self.employee_account_id),
            "email": self.email,
            "display_name": self.display_name,
            "department_id": str(self.department_id),
            "role_id": str(self.role_id),
            "preferred_language": self.preferred_language.value,
        }


@dataclass(frozen=True, slots=True)
class EmployeeAccountRevised:
    """The tenant admin changed at least one field of an employee account (FR-06). The audit log records it."""

    employee_account_id: UUID
    revised_by_account_id: UUID
    changed_values: Mapping[str, str]  # each changed field and its new value, as text

    def audited_values(self) -> dict[str, str]:
        return {"employee_account_id": str(self.employee_account_id), **self.changed_values}


@dataclass(frozen=True, slots=True)
class EmployeeAccountDeactivated:
    """The tenant admin deactivated an employee account and removed its delegations (FR-06). The audit log records it."""

    employee_account_id: UUID
    deactivated_by_account_id: UUID
    removed_delegated_permission_codes: tuple[str, ...]

    def audited_values(self) -> dict[str, str]:
        values = {"employee_account_id": str(self.employee_account_id)}
        if self.removed_delegated_permission_codes:
            values["removed_delegated_permission_codes"] = ", ".join(self.removed_delegated_permission_codes)
        return values


@dataclass(frozen=True, slots=True)
class EmployeeAccountReactivated:
    """The tenant admin reactivated an employee account (FR-06); its password did not change. The audit log records it."""

    employee_account_id: UUID
    reactivated_by_account_id: UUID

    def audited_values(self) -> dict[str, str]:
        return {"employee_account_id": str(self.employee_account_id)}
