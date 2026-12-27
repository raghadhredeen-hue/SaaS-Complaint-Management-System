from core_service.authentication.permission_catalog import PermissionCode
from core_service.domain_rule_violation import DomainRuleViolation


class AccountLacksPermission(DomainRuleViolation):
    def __init__(self, required_permission_code: PermissionCode | None = None) -> None:
        details = {"required_permission_code": str(required_permission_code)} if required_permission_code else {}
        super().__init__("The authenticated account is not allowed to perform this action.", details)


class AuthenticationRequired(DomainRuleViolation):
    """No access token, or one that is invalid or expired, or the account is no longer active."""

    def __init__(self) -> None:
        super().__init__("Log in to continue.")


class LoginRefused(DomainRuleViolation):
    """Unknown email, wrong password or inactive account: one answer for all, so emails cannot be guessed."""

    def __init__(self) -> None:
        super().__init__("The email or the password is not correct.")


class LoginPortalMismatch(DomainRuleViolation):
    """The password is right, but the account logs in on another of the organization's login pages (`login_portal.py`).

    Raised only after the password is verified, so it tells nothing to someone without it."""

    def __init__(self, account_portal) -> None:
        super().__init__("This account logs in on another login page.", {"account_portal": str(account_portal)})


class LoginTemporarilyLocked(DomainRuleViolation):
    """Too many wrong passwords in a row for this email: its logins wait (`login_attempt_limit.py`). Said for any email."""

    def __init__(self, locked_until, now) -> None:
        super().__init__(
            "Too many failed logins in a row; try again later.",
            {"locked_until": locked_until.isoformat(), "retry_after_seconds": max(1, int((locked_until - now).total_seconds()))},
        )


class RegistrationsLimitReached(DomainRuleViolation):
    """Too many registrations from one network address in the last hour (`registration_limit.py`)."""

    def __init__(self, registration_kind: str, next_registration_allowed_at) -> None:
        super().__init__(
            "Too many registrations from this address; try again later.",
            {"registration_kind": registration_kind, "next_registration_allowed_at": next_registration_allowed_at.isoformat()},
        )


class PasswordResetLinkInvalid(DomainRuleViolation):
    """Expired, already used, forged, for another tenant, or for an account that is no longer active: one answer for all."""

    def __init__(self) -> None:
        super().__init__("This password reset link is no longer valid. Ask for a new one.")


class PasswordResetRequestsLimitReached(DomainRuleViolation):
    """Too soon for another reset link to this address (`password_reset_request_limit.py`). Said for any address."""

    def __init__(self, next_request_allowed_at, links_left: int) -> None:
        super().__init__(
            "Too soon for another password reset link to this address.",
            {"next_request_allowed_at": next_request_allowed_at.isoformat(), "links_left": links_left},
        )


class AccountIsNotAnActiveTenantEmployee(DomainRuleViolation):
    """A complaint can be assigned, and a permission delegated, only to an active employee of this tenant."""

    def __init__(self, account_id) -> None:
        super().__init__("This account is not an active employee of the tenant.", {"account_id": str(account_id)})


class PermissionCodeNotDelegable(DomainRuleViolation):
    def __init__(self, permission_code) -> None:
        super().__init__("This permission cannot be delegated.", {"permission_code": str(permission_code)})


class PermissionDelegationAlreadyGranted(DomainRuleViolation):
    def __init__(self) -> None:
        super().__init__("This employee already holds this delegated permission.")


class PermissionDelegationNotFound(DomainRuleViolation):
    def __init__(self, permission_delegation_id) -> None:
        super().__init__("No such permission delegation.", {"permission_delegation_id": str(permission_delegation_id)})


class EmailAlreadyRegistered(DomainRuleViolation):
    """Customer registration (FR-38) or a new employee (FR-06): an account of this tenant already uses this email
    (compared without case)."""

    def __init__(self) -> None:
        super().__init__("An account with this email already exists in this organization.")


class EmailAddressInvalid(DomainRuleViolation):
    def __init__(self) -> None:
        super().__init__("This is not a valid email address.")


class PhoneNumberInvalid(DomainRuleViolation):
    """Digits, spaces, dashes, parentheses and a leading +, at least 6 digits, 30 characters at most."""

    def __init__(self) -> None:
        super().__init__("This is not a valid phone number.")


class CurrentPasswordIncorrect(DomainRuleViolation):
    """Changing a known password (FR-27) needs the current one."""

    def __init__(self) -> None:
        super().__init__("The current password is not correct.")


class EmployeeAccountNotFound(DomainRuleViolation):
    """No employee account of this tenant has this id (a tenant admin or a customer is not edited as an employee)."""

    def __init__(self, employee_account_id) -> None:
        super().__init__("No such employee account.", {"employee_account_id": str(employee_account_id)})


class EmployeeHasUnclosedAssignedComplaints(DomainRuleViolation):
    """An employee is deactivated only once no complaint that is not closed is assigned to them (FR-06)."""

    def __init__(self, employee_account_id, unclosed_assigned_complaint_count: int) -> None:
        super().__init__(
            "The employee still has assigned complaints that are not closed.",
            {"employee_account_id": str(employee_account_id), "unclosed_assigned_complaint_count": unclosed_assigned_complaint_count},
        )


class EmployeeDepartmentNotAssignable(DomainRuleViolation):
    """An employee belongs to an active department of the tenant (FR-06)."""

    def __init__(self, department_id) -> None:
        super().__init__("This department does not exist or is not active.", {"department_id": str(department_id)})


class EmployeeRoleNotAssignable(DomainRuleViolation):
    """Every employee has one role of the tenant (FR-07)."""

    def __init__(self, role_id) -> None:
        super().__init__("This role does not exist.", {"role_id": str(role_id)})


class RoleNotFound(DomainRuleViolation):
    def __init__(self, role_id) -> None:
        super().__init__("No such role.", {"role_id": str(role_id)})


class RoleNameTaken(DomainRuleViolation):
    """Role names are unique in each language, compared without case and extra spaces (FR-07)."""

    def __init__(self, language: str) -> None:
        super().__init__("Another role already has this name.", {"language": language})


class RolePermissionCodeNotAssignable(DomainRuleViolation):
    """A role holds only the employee's own permissions (FR-07)."""

    def __init__(self, permission_code) -> None:
        super().__init__("A role cannot hold this permission.", {"permission_code": str(permission_code)})


class DefaultRoleCannotBeDeleted(DomainRuleViolation):
    def __init__(self) -> None:
        super().__init__("The default role cannot be deleted.")


class RoleHasEmployees(DomainRuleViolation):
    """A role is deleted only once its employees were moved to another role (FR-07)."""

    def __init__(self, employee_count: int) -> None:
        super().__init__("Employees still have this role.", {"employee_count": employee_count})
