"""`EmployeeAccountManagement`: the tenant admin creates employee accounts and edits them (FR-06).

Creating an employee:
1. The name, the email, the department, the role and the language come from the tenant admin. The
   email is the login name: it must be free in the tenant (compared without case) and never changes
   later. The department must be an active department of the tenant, and the role one of its roles
   (FR-07).
2. The account is active at once, with a random password nobody knows.
3. `EmployeeAccountCreated` is dispatched. In the same transaction the audit log records it, and an
   email with a "set your password" link goes to the employee through the outbox. The link is the
   password reset link (same token, same page, works once) with a longer lifetime:
   `EMPLOYEE_INVITATION_LINK_LIFETIME`. When it has expired, "Forgot your password?" sends a new one.

Editing an employee changes the name, the department, the role or the language, never the email.
Saving the same values records nothing; a change dispatches `EmployeeAccountRevised` for the audit log.

Deactivating an employee is not part of this work (postponed by the team).
"""

import secrets
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import timedelta
from typing import TypedDict
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import (
    EmailAddressInvalid,
    EmailAlreadyRegistered,
    EmployeeAccountNotFound,
    EmployeeDepartmentNotAssignable,
    EmployeeRoleNotAssignable,
)
from core_service.authentication.authentication_domain_events import (
    EmployeeAccountCreated,
    EmployeeAccountRevised,
)
from core_service.authentication.password_hashing import hash_password
from core_service.authentication.password_reset_token_issuance import PasswordResetTokenIssuance
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount, is_plausible_email
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.authentication.role_repository_protocols import AssignableRoleReader
from core_service.repositories.authentication.user_account_repository_protocols import (
    EmployeeAccountWriter,
    UserAccountCredentialsReader,
    UserAccountWriter,
)
from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentReader
from core_service.subscription_limits.subscription_plan import NO_PLAN_LIMIT, SubscriptionPlanLimit

EMPLOYEE_INVITATION_LINK_LIFETIME = timedelta(hours=72)


@dataclass(frozen=True, slots=True)
class EmployeeAccountForm:
    display_name: str
    email: str
    department_id: UUID
    role_id: UUID
    preferred_language: InterfaceLanguage


class EmployeeAccountChanges(TypedDict, total=False):
    """The fields an edit may change. Only the keys present are changed; the email is never one of them."""

    display_name: str
    department_id: UUID
    role_id: UUID
    preferred_language: InterfaceLanguage


if TYPE_CHECKING:
    from core_service.subscription_limits.subscription_limit_enforcement import SubscriptionLimitEnforcement


class EmployeeAccountManagement:
    def __init__(
        self,
        user_account_credentials_reader: UserAccountCredentialsReader,
        user_account_writer: UserAccountWriter,
        employee_account_writer: EmployeeAccountWriter,
        department_reader: DepartmentReader,
        assignable_role_reader: AssignableRoleReader,
        invitation_token_issuance: PasswordResetTokenIssuance,
        domain_event_dispatcher: DomainEventDispatcher,
        set_password_url: Callable[[str], str],
        new_account_id: Callable[[], UUID] = uuid4,
        *,
        subscription_limit_enforcement: "SubscriptionLimitEnforcement | None" = None,
        plan_limit: SubscriptionPlanLimit = NO_PLAN_LIMIT,
    ) -> None:
        """The plan's active employee limit (D11) is enforced when `subscription_limit_enforcement` is given."""
        self._subscription_limit_enforcement = subscription_limit_enforcement
        self._plan_limit = plan_limit
        self._credentials_reader = user_account_credentials_reader
        self._account_writer = user_account_writer
        self._employee_writer = employee_account_writer
        self._department_reader = department_reader
        self._role_reader = assignable_role_reader
        self._invitation_token_issuance = invitation_token_issuance
        self._domain_event_dispatcher = domain_event_dispatcher
        self._set_password_url = set_password_url
        self._new_account_id = new_account_id

    def create_employee_account(self, form: EmployeeAccountForm, created_by_account_id: UUID, tenant_id: UUID) -> UserAccount:
        email = form.email.strip()
        if not is_plausible_email(email):
            raise EmailAddressInvalid()
        if self._credentials_reader.find_credentials_by_email(email) is not None:
            raise EmailAlreadyRegistered()
        self._ensure_department_is_assignable(form.department_id)
        if self._subscription_limit_enforcement is not None:
            from core_service.subscription_limits.subscription_limit_enforcement import PlanLimitKind

            self._subscription_limit_enforcement.ensure_tenant_within_plan_limit(
                self._plan_limit, PlanLimitKind.ACTIVE_EMPLOYEE_ACCOUNTS
            )
        self._ensure_role_is_assignable(form.role_id)
        account = UserAccount(
            user_account_id=self._new_account_id(),
            email=email,
            display_name=_cleaned_display_name(form.display_name),
            account_type=AccountType.TENANT_EMPLOYEE,
            preferred_language=form.preferred_language,
            is_active=True,
            department_id=form.department_id,
            role_id=form.role_id,
        )
        self._account_writer.add_user_account(account, hash_password(secrets.token_urlsafe(32)))
        token = self._invitation_token_issuance.issue_password_reset_token(
            account.user_account_id, tenant_id, account.password_version
        )
        self._domain_event_dispatcher.dispatch(
            EmployeeAccountCreated(
                employee_account_id=account.user_account_id,
                email=account.email,
                display_name=account.display_name,
                department_id=form.department_id,
                role_id=form.role_id,
                preferred_language=account.preferred_language,
                created_by_account_id=created_by_account_id,
                set_password_url=self._set_password_url(token),
                link_lifetime_hours=int(self._invitation_token_issuance.lifetime.total_seconds() // 3600),
            )
        )
        return account

    def revise_employee_account(
        self, employee_account_id: UUID, changes: EmployeeAccountChanges, revised_by_account_id: UUID
    ) -> UserAccount:
        current = self._employee_writer.lock_employee_account(employee_account_id)
        if current is None:
            raise EmployeeAccountNotFound(employee_account_id)
        revised = replace(
            current,
            display_name=_cleaned_display_name(changes.get("display_name", current.display_name)),
            department_id=changes.get("department_id", current.department_id),
            role_id=changes.get("role_id", current.role_id),
            preferred_language=changes.get("preferred_language", current.preferred_language),
        )
        changed_values = _changed_values(current, revised)
        if not changed_values:
            return current
        if "department_id" in changed_values:
            self._ensure_department_is_assignable(revised.department_id)
        if "role_id" in changed_values:
            self._ensure_role_is_assignable(revised.role_id)
        self._employee_writer.save_employee_account(revised)
        self._domain_event_dispatcher.dispatch(
            EmployeeAccountRevised(employee_account_id, revised_by_account_id, changed_values)
        )
        return revised

    def _ensure_department_is_assignable(self, department_id: UUID | None) -> None:
        department = self._department_reader.find_department(department_id) if department_id is not None else None
        if department is None or not department.is_active:
            raise EmployeeDepartmentNotAssignable(department_id)

    def _ensure_role_is_assignable(self, role_id: UUID | None) -> None:
        if role_id is None or self._role_reader.find_role_for_assignment(role_id) is None:
            raise EmployeeRoleNotAssignable(role_id)


def _cleaned_display_name(display_name: str) -> str:
    return " ".join(display_name.split())


def _changed_values(current: UserAccount, revised: UserAccount) -> dict[str, str]:
    """Each changed field and its new value, as text (the audit entry stores text)."""
    changed: dict[str, str] = {}
    if revised.display_name != current.display_name:
        changed["display_name"] = revised.display_name
    if revised.department_id != current.department_id:
        changed["department_id"] = str(revised.department_id)
    if revised.role_id != current.role_id:
        changed["role_id"] = str(revised.role_id)
    if revised.preferred_language != current.preferred_language:
        changed["preferred_language"] = revised.preferred_language.value
    return changed
