"""`TenantAccountManagement`: the tenants of the platform (FR-01).

A tenant comes into being in one of two ways, each with its own database, provisioned at once:
- **The super admin creates it** (`create_tenant`): it is active at once, and its first tenant
  admin is emailed a "set your password" link (`TenantAdminAccountInvited`, the password reset
  link with the employee invitation's 72-hour lifetime).
- **It registers itself** (`register_tenant`, the public registration page): its tenant admin
  chooses their password there, and the tenant waits for the super admin's approval
  (`pending_approval`); the Tenant Resolver refuses it until then.

The address (`tenant_slug`) names the subdomain and the database, so it never changes; it is
3 to 40 lowercase letters, digits or hyphens, and unique. The super admin may change the
registered name and the access status, along `ALLOWED_ACCESS_STATUS_CHANGES` only: approving a
pending tenant (its tenant admins are then emailed that they can log in,
`TenantRegistrationApproved`), suspending an active one, reactivating a suspended one. A
suspended tenant is refused from its next request on; its data stays as it is.

The approval email is queued in the tenant's own database, the status in the directory's: the
two cannot share a transaction. The status is changed and flushed first, then the email is
committed with the tenant, and the directory commits last (at the end of the request).
"""

import base64
import binascii
import logging
import secrets
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol, TypedDict
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import EmailAddressInvalid
from core_service.authentication.password_hashing import hash_password
from core_service.authentication.password_reset_token_issuance import PasswordResetTokenIssuance
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount, is_plausible_email
from core_service.notifications_and_audit.email_notification_delivery import EmailNotificationKind
from core_service.notifications_and_audit.notification_email_composition import NotificationEmailQueuing
from core_service.platform_administration.platform_administration_domain_errors import (
    RejectionReasonInvalid,
    SubscriptionPlanNotFound,
    TenantAccessStatusChangeNotAllowed,
    TenantAccountNotFound,
    TenantProvisioningUnavailable,
)
from core_service.platform_administration.platform_administration_domain_events import (
    TenantAdminAccountInvited,
    TenantRegistrationApproved,
)
from core_service.platform_administration.platform_audit_log import PlatformAuditLogRecorder
from core_service.platform_administration.platform_audit_log_entry import PlatformAction
from core_service.repositories.authentication.user_account_repository_protocols import (
    TenantAdminAccountReader,
    UserAccountWriter,
)
from core_service.repositories.directory_db.subscription_plan_repository import SubscriptionPlanReader
from core_service.repositories.directory_db.tenant_directory_repository import (
    TenantAccountWriter,
    TenantDirectoryReader,
    TenantDirectoryWriter,
)
from core_service.repositories.tenant_database_session import TenantUnitOfWork
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_directory_entry import (
    TenantAccessStatus,
    TenantDirectoryEntry,
    TenantRegistrationSource,
)
from core_service.tenant_resolver.tenant_resolver_domain_errors import TenantSlugTaken
from core_service.tenant_setup.tenant_database_provisioning import FirstAccountsAddition, tenant_database_name_for
from core_service.tenant_setup.tenant_profile import DEFAULT_TENANT_TIME_ZONE
from core_service.tenant_setup.tenant_time_zone import ensure_known_time_zone

logger = logging.getLogger(__name__)
MAXIMUM_REJECTION_REASON_LENGTH = 500

ALLOWED_ACCESS_STATUS_CHANGES: frozenset[tuple[TenantAccessStatus, TenantAccessStatus]] = frozenset({
    (TenantAccessStatus.PENDING_APPROVAL, TenantAccessStatus.ACTIVE),  # approval
    (TenantAccessStatus.ACTIVE, TenantAccessStatus.SUSPENDED),
    (TenantAccessStatus.SUSPENDED, TenantAccessStatus.ACTIVE),
})


_STATUS_CHANGE_ACTIONS: dict[tuple[TenantAccessStatus, TenantAccessStatus], PlatformAction] = {
    (TenantAccessStatus.PENDING_APPROVAL, TenantAccessStatus.ACTIVE): PlatformAction.TENANT_REGISTRATION_APPROVED,
    (TenantAccessStatus.ACTIVE, TenantAccessStatus.SUSPENDED): PlatformAction.TENANT_SUSPENDED,
    (TenantAccessStatus.SUSPENDED, TenantAccessStatus.ACTIVE): PlatformAction.TENANT_REACTIVATED,
}


@dataclass(frozen=True, slots=True)
class FirstTenantAdmin:
    display_name: str
    email: str
    preferred_language: InterfaceLanguage


@dataclass(frozen=True, slots=True)
class TenantInitialLogo:
    content: bytes
    file_name: str


@dataclass(frozen=True, slots=True)
class TenantCreationForm:
    """The super admin's form: the tenant and its first tenant admin, who sets their password from an email."""

    display_name: str
    tenant_slug: str
    tenant_admin: FirstTenantAdmin
    time_zone: str = DEFAULT_TENANT_TIME_ZONE  # step 7b
    initial_logo: TenantInitialLogo | None = None


@dataclass(frozen=True, slots=True)
class TenantRegistrationForm:
    """The public registration form: the tenant admin also chooses their password."""

    display_name: str
    tenant_slug: str
    tenant_admin: FirstTenantAdmin
    password: str
    time_zone: str = DEFAULT_TENANT_TIME_ZONE  # step 7b
    initial_logo: TenantInitialLogo | None = None


class TenantAccountChanges(TypedDict, total=False):
    display_name: str
    access_status: TenantAccessStatus
    subscription_plan_id: UUID


class TenantProvisioner(Protocol):
    """`TenantDatabaseProvisioning`, seen from here."""

    def provision_tenant(
        self,
        tenant_slug: str,
        display_name: str,
        tenant_directory_writer: TenantDirectoryWriter,
        *,
        access_status: TenantAccessStatus,
        registration_source: TenantRegistrationSource,
        add_first_accounts: FirstAccountsAddition | None,
        time_zone: str,
        initial_logo: TenantInitialLogo | None = None,
    ) -> TenantDirectoryEntry: ...


class TenantDirectoryForManagement(TenantDirectoryReader, TenantDirectoryWriter, TenantAccountWriter, Protocol):
    pass


class TenantAccountManagement:
    def __init__(
        self,
        tenant_directory: TenantDirectoryForManagement,
        tenant_provisioner: TenantProvisioner | None,
        open_tenant_unit_of_work: Callable[[ResolvedTenant], AbstractContextManager[TenantUnitOfWork]],
        user_account_writer_for: Callable[[Session], UserAccountWriter],
        invitation_token_issuance: PasswordResetTokenIssuance,
        set_password_url: Callable[[str, str], str],
        subscription_plans: SubscriptionPlanReader,
        platform_audit_log_recorder: PlatformAuditLogRecorder,
        platform_email_queuing: NotificationEmailQueuing,
        tenant_admin_reader_for: Callable[[Session], TenantAdminAccountReader],
        drop_tenant_database: Callable[[str], None],
        new_account_id: Callable[[], UUID] = uuid4,
    ) -> None:
        """`tenant_provisioner` is None when the server cannot create databases (no POSTGRESQL_ADMIN_URL).
        `set_password_url(tenant_slug, token)` is the new tenant admin's link."""
        self._directory = tenant_directory
        self._provisioner = tenant_provisioner
        self._open_tenant_unit_of_work = open_tenant_unit_of_work
        self._user_account_writer_for = user_account_writer_for
        self._invitation_token_issuance = invitation_token_issuance
        self._set_password_url = set_password_url
        self._plans = subscription_plans
        self._log = platform_audit_log_recorder
        self._platform_email_queuing = platform_email_queuing
        self._tenant_admin_reader_for = tenant_admin_reader_for
        self._drop_tenant_database = drop_tenant_database
        self._new_account_id = new_account_id

    def list_tenants(self) -> list[TenantDirectoryEntry]:
        """The tenants waiting for approval first, then by registered name."""
        return sorted(
            self._directory.list_tenants(),
            key=lambda entry: (entry.access_status is not TenantAccessStatus.PENDING_APPROVAL, entry.display_name.casefold()),
        )

    def create_tenant(self, form: TenantCreationForm, performed_by_super_admin_account_id: UUID) -> TenantDirectoryEntry:
        tenant_slug, display_name, admin = self._checked(form.tenant_slug, form.display_name, form.tenant_admin)
        time_zone = ensure_known_time_zone(form.time_zone)

        def add_tenant_admin(unit: TenantUnitOfWork, tenant: ResolvedTenant) -> None:
            account = self._add_tenant_admin(unit.session, admin, hash_password(secrets.token_urlsafe(32)))
            token = self._invitation_token_issuance.issue_password_reset_token(
                account.user_account_id, tenant.tenant_id, account.password_version
            )
            unit.domain_event_dispatcher.dispatch(
                TenantAdminAccountInvited(
                    tenant_admin_account_id=account.user_account_id,
                    email=account.email,
                    display_name=account.display_name,
                    preferred_language=account.preferred_language,
                    set_password_url=self._set_password_url(tenant.tenant_slug, token),
                    link_lifetime_hours=int(self._invitation_token_issuance.lifetime.total_seconds() // 3600),
                )
            )

        created = self._provision(
            tenant_slug, display_name, TenantAccessStatus.ACTIVE, TenantRegistrationSource.SUPER_ADMIN, add_tenant_admin,
            time_zone, form.initial_logo,
        )
        self._record(PlatformAction.TENANT_CREATED, performed_by_super_admin_account_id, created)
        return created

    def register_tenant(self, form: TenantRegistrationForm) -> TenantDirectoryEntry:
        tenant_slug, display_name, admin = self._checked(form.tenant_slug, form.display_name, form.tenant_admin)
        time_zone = ensure_known_time_zone(form.time_zone)
        password_hash = hash_password(form.password)

        def add_tenant_admin(unit: TenantUnitOfWork, _tenant: ResolvedTenant) -> None:
            self._add_tenant_admin(unit.session, admin, password_hash)

        return self._provision(
            tenant_slug, display_name, TenantAccessStatus.PENDING_APPROVAL, TenantRegistrationSource.SELF_REGISTRATION,
            add_tenant_admin, time_zone, form.initial_logo,
        )

    def revise_tenant(
        self, tenant_id: UUID, changes: TenantAccountChanges, performed_by_super_admin_account_id: UUID
    ) -> TenantDirectoryEntry:
        """Each aspect that changed (name, status, plan) is one platform log entry."""
        current = self._directory.lock_tenant(tenant_id)
        if current is None:
            raise TenantAccountNotFound(tenant_id)
        display_name = _cleaned(changes.get("display_name", current.display_name))
        access_status = changes.get("access_status", current.access_status)
        if access_status is not current.access_status and (current.access_status, access_status) not in ALLOWED_ACCESS_STATUS_CHANGES:
            raise TenantAccessStatusChangeNotAllowed(current.access_status, access_status)
        plan_id = changes.get("subscription_plan_id", current.subscription_plan_id)
        new_plan = self._plans.find_plan(plan_id) if plan_id != current.subscription_plan_id else None
        if plan_id != current.subscription_plan_id and new_plan is None:
            raise SubscriptionPlanNotFound(plan_id)

        revised = self._directory.save_tenant_name_and_access_status(tenant_id, display_name, access_status)
        if display_name != current.display_name:
            self._record(PlatformAction.TENANT_RENAMED, performed_by_super_admin_account_id, revised,
                         {"tenant_slug": revised.tenant_slug, "before": current.display_name, "after": display_name})
        if access_status is not current.access_status:
            self._record(_STATUS_CHANGE_ACTIONS[(current.access_status, access_status)], performed_by_super_admin_account_id, revised)
        if new_plan is not None:
            old_plan = self._plans.find_plan(current.subscription_plan_id) if current.subscription_plan_id else None
            revised = self._directory.save_tenant_subscription_plan(tenant_id, new_plan.subscription_plan_id)
            self._record(
                PlatformAction.TENANT_SUBSCRIPTION_PLAN_CHANGED, performed_by_super_admin_account_id, revised,
                {
                    "tenant_display_name": revised.display_name, "tenant_slug": revised.tenant_slug,
                    "before": {"name_ar": old_plan.name_ar, "name_en": old_plan.name_en} if old_plan else None,
                    "after": {"name_ar": new_plan.name_ar, "name_en": new_plan.name_en},
                },
                subscription_plan_id=new_plan.subscription_plan_id,
            )
        if current.access_status is TenantAccessStatus.PENDING_APPROVAL and access_status is TenantAccessStatus.ACTIVE:
            tenant = ResolvedTenant(revised.tenant_id, revised.tenant_slug, revised.database_name, revised.display_name)
            with self._open_tenant_unit_of_work(tenant) as unit:
                unit.domain_event_dispatcher.dispatch(TenantRegistrationApproved(tenant_id))
        return revised

    def reject_tenant_registration(self, tenant_id: UUID, reason: str, performed_by_super_admin_account_id: UUID) -> str:
        """Only a pending registration. Emails its tenant admins the reason from the platform's outbox, logs it,
        and forgets the tenant; returns its database name, dropped once this directory transaction is committed
        (`drop_rejected_tenant_database`), so a failed commit never leaves a tenant without its database."""
        current = self._directory.lock_tenant(tenant_id)
        if current is None:
            raise TenantAccountNotFound(tenant_id)
        if current.access_status is not TenantAccessStatus.PENDING_APPROVAL:
            raise TenantAccessStatusChangeNotAllowed(current.access_status, current.access_status)
        reason = " ".join(reason.split())
        if not 1 <= len(reason) <= MAXIMUM_REJECTION_REASON_LENGTH:
            raise RejectionReasonInvalid()
        tenant = ResolvedTenant(current.tenant_id, current.tenant_slug, current.database_name, current.display_name)
        with self._open_tenant_unit_of_work(tenant) as unit:
            tenant_admins = self._tenant_admin_reader_for(unit.session).list_active_tenant_admin_accounts()
        for tenant_admin in tenant_admins:
            self._platform_email_queuing.queue_email(
                EmailNotificationKind.TENANT_REGISTRATION_REJECTED, tenant_admin.preferred_language.value, tenant_admin.email,
                complaint_id=None, tenant_admin_display_name=tenant_admin.display_name,
                organization_name=current.display_name, tenant_slug=current.tenant_slug, reason=reason,
            )
        first_admin = tenant_admins[0] if tenant_admins else None
        self._record(
            PlatformAction.TENANT_REGISTRATION_REJECTED, performed_by_super_admin_account_id, current,
            {
                "tenant_display_name": current.display_name, "tenant_slug": current.tenant_slug,
                "tenant_admin_display_name": first_admin.display_name if first_admin else None,
                "tenant_admin_email": first_admin.email if first_admin else None,
                "reason": reason,
            },
        )
        self._directory.delete_tenant(tenant_id)
        return current.database_name

    def drop_rejected_tenant_database(self, database_name: str) -> None:
        """After the commit. A failure leaves a database no tenant points to: logged, for an operator to drop."""
        try:
            self._drop_tenant_database(database_name)
        except Exception:
            logger.exception("Could not drop the database %s of a rejected registration.", database_name)

    def _record(
        self,
        platform_action: PlatformAction,
        performed_by_super_admin_account_id: UUID,
        tenant: TenantDirectoryEntry,
        action_details: dict[str, object] | None = None,
        subscription_plan_id: UUID | None = None,
    ) -> None:
        self._log.record(
            platform_action, performed_by_super_admin_account_id, tenant_id=tenant.tenant_id,
            subscription_plan_id=subscription_plan_id,
            action_details=action_details or {"tenant_display_name": tenant.display_name, "tenant_slug": tenant.tenant_slug},
        )

    def _checked(self, tenant_slug: str, display_name: str, admin: FirstTenantAdmin) -> tuple[str, str, FirstTenantAdmin]:
        tenant_slug = tenant_slug.strip().lower()
        tenant_database_name_for(tenant_slug)  # raises TenantSlugInvalid
        email = admin.email.strip()
        if not is_plausible_email(email):
            raise EmailAddressInvalid()
        if self._directory.find_tenant_by_slug(tenant_slug) is not None:
            raise TenantSlugTaken()
        return tenant_slug, _cleaned(display_name), FirstTenantAdmin(_cleaned(admin.display_name), email, admin.preferred_language)

    def _provision(
        self,
        tenant_slug: str,
        display_name: str,
        access_status: TenantAccessStatus,
        registration_source: TenantRegistrationSource,
        add_first_accounts: FirstAccountsAddition,
        time_zone: str,
        initial_logo: TenantInitialLogo | None = None,
    ) -> TenantDirectoryEntry:
        if self._provisioner is None:
            raise TenantProvisioningUnavailable()
        return self._provisioner.provision_tenant(
            tenant_slug, display_name, self._directory,
            access_status=access_status, registration_source=registration_source, add_first_accounts=add_first_accounts,
            time_zone=time_zone, initial_logo=initial_logo,
        )

    def _add_tenant_admin(self, session: Session, admin: FirstTenantAdmin, password_hash: str) -> UserAccount:
        account = UserAccount(
            user_account_id=self._new_account_id(),
            email=admin.email,
            display_name=admin.display_name,
            account_type=AccountType.TENANT_ADMIN,
            preferred_language=admin.preferred_language,
            is_active=True,
        )
        self._user_account_writer_for(session).add_user_account(account, password_hash)
        return account


def _cleaned(text: str) -> str:
    return " ".join(text.split())
