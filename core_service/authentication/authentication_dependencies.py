"""Wiring of identity and access (DIP): the only place that picks the SQLAlchemy implementations."""

from datetime import UTC, datetime
from uuid import UUID

from fastapi import Depends, Request

from core_service.authentication.access_token_dependency import get_access_token_issuance
from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.account_permission_codes import AccountPermissionCodes
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.authentication.login_attempt_limit import LoginAttemptLimit
from core_service.authentication.password_change import PasswordChange
from core_service.authentication.password_reset import PasswordReset
from core_service.authentication.password_reset_token_issuance import PasswordResetTokenIssuance
from core_service.authentication.permission_delegations.permission_delegation_editing import (
    PermissionDelegationEditor,
)
from core_service.authentication.registration_limit import RegistrationLimit
from core_service.authentication.roles_and_permissions.role_management import RoleManagement
from core_service.authentication.user_account_login import UserAccountLogin
from core_service.authentication.user_accounts.active_tenant_employee_check import ActiveTenantEmployeeCheck
from core_service.authentication.user_accounts.customer_registration import CustomerRegistration
from core_service.authentication.user_accounts.employee_account_activation import EmployeeAccountActivation
from core_service.authentication.user_accounts.employee_account_management import EmployeeAccountManagement
from core_service.authentication.user_accounts.own_profile_editing import OwnProfileEditor
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.authentication.failed_login_repository import SqlAlchemyFailedLoginRecords
from core_service.repositories.authentication.failed_login_tables import FailedLoginRow
from core_service.repositories.authentication.password_reset_request_repository import (
    SqlAlchemyPasswordResetRequestRepository,
)
from core_service.repositories.authentication.permission_delegation_repository import (
    SqlAlchemyPermissionDelegationRepository,
)
from core_service.repositories.authentication.permission_delegation_repository_protocols import (
    PermissionDelegationReader,
)
from core_service.repositories.authentication.role_repository import SqlAlchemyRoleRepository
from core_service.repositories.authentication.role_repository_protocols import RoleReader
from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
from core_service.repositories.authentication.user_account_repository_protocols import (
    AccountDisplayNameReader,
    ActiveUserAccountReader,
    EmployeeAccountReader,
)
from core_service.repositories.complaint_lifecycle.complaint_record_repository import (
    SqlAlchemyComplaintRecordRepository,
)
from core_service.repositories.tenant_database_session import TenantDatabaseSession, get_domain_event_dispatcher
from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository
from core_service.subscription_limits.subscription_limit_enforcement import subscription_limit_enforcement_for
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant


def get_active_user_account_reader(tenant_database_session: TenantDatabaseSession) -> ActiveUserAccountReader:
    return SqlAlchemyUserAccountRepository(tenant_database_session)


def get_employee_account_reader(tenant_database_session: TenantDatabaseSession) -> EmployeeAccountReader:
    return SqlAlchemyUserAccountRepository(tenant_database_session)


def active_tenant_employee_check_for(tenant_database_session) -> ActiveTenantEmployeeCheck:
    return ActiveTenantEmployeeCheck(SqlAlchemyUserAccountRepository(tenant_database_session))


def get_account_permission_codes(tenant_database_session: TenantDatabaseSession) -> AccountPermissionCodes:
    return AccountPermissionCodes(
        SqlAlchemyPermissionDelegationRepository(tenant_database_session), SqlAlchemyRoleRepository(tenant_database_session)
    )


def get_role_reader(tenant_database_session: TenantDatabaseSession) -> RoleReader:
    return SqlAlchemyRoleRepository(tenant_database_session)


def get_role_management(tenant_database_session: TenantDatabaseSession) -> RoleManagement:
    return RoleManagement(SqlAlchemyRoleRepository(tenant_database_session))


def get_permission_delegation_reader(tenant_database_session: TenantDatabaseSession) -> PermissionDelegationReader:
    return SqlAlchemyPermissionDelegationRepository(tenant_database_session)


def get_permission_delegation_editor(tenant_database_session: TenantDatabaseSession) -> PermissionDelegationEditor:
    repository = SqlAlchemyPermissionDelegationRepository(tenant_database_session)
    return PermissionDelegationEditor(
        repository, repository, active_tenant_employee_check_for(tenant_database_session), lambda: datetime.now(UTC)
    )


def get_account_display_name_reader(tenant_database_session: TenantDatabaseSession) -> AccountDisplayNameReader:
    return SqlAlchemyUserAccountRepository(tenant_database_session)


def get_complaint_visibility_check(tenant_database_session: TenantDatabaseSession) -> ComplaintVisibilityCheck:
    return ComplaintVisibilityCheck(SqlAlchemyComplaintRecordRepository(tenant_database_session))


def get_user_account_login(
    request: Request,
    tenant_database_session: TenantDatabaseSession,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    access_token_issuance: AccessTokenIssuance = Depends(get_access_token_issuance),
) -> UserAccountLogin:
    """The failed logins are counted in their own sessions on the tenant's database (`login_attempt_limit.py`)."""
    connection_pooler = request.app.state.connection_pooler
    failed_logins = SqlAlchemyFailedLoginRecords(lambda: connection_pooler.session_for_tenant(tenant), FailedLoginRow)
    return UserAccountLogin(
        SqlAlchemyUserAccountRepository(tenant_database_session), access_token_issuance, LoginAttemptLimit(failed_logins)
    )


def get_registration_limit(request: Request) -> RegistrationLimit:
    """Accepted registrations per address, for every tenant at once, in the directory database (step 21)."""
    from core_service.repositories.directory_db.registration_record_repository import SqlAlchemyRegistrationRecords

    return RegistrationLimit(SqlAlchemyRegistrationRecords(request.app.state.directory_session_factory))


def get_password_reset_token_issuance(request: Request) -> PasswordResetTokenIssuance:
    return request.app.state.password_reset_token_issuance


def get_employee_invitation_token_issuance(request: Request) -> PasswordResetTokenIssuance:
    """The password reset token with the longer lifetime of a new employee's link (FR-06)."""
    return request.app.state.employee_invitation_token_issuance


def get_password_reset(
    request: Request,
    tenant_database_session: TenantDatabaseSession,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
    password_reset_token_issuance: PasswordResetTokenIssuance = Depends(get_password_reset_token_issuance),
) -> PasswordReset:
    repository = SqlAlchemyUserAccountRepository(tenant_database_session)
    settings = request.app.state.settings
    return PasswordReset(
        repository,
        repository,
        repository,
        SqlAlchemyPasswordResetRequestRepository(tenant_database_session),
        password_reset_token_issuance,
        domain_event_dispatcher,
        lambda token, login_portal: settings.password_reset_url(tenant.tenant_slug, token, login_portal),
    )


def get_customer_registration(
    tenant_database_session: TenantDatabaseSession,
    access_token_issuance: AccessTokenIssuance = Depends(get_access_token_issuance),
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> CustomerRegistration:
    repository = SqlAlchemyUserAccountRepository(tenant_database_session)
    return CustomerRegistration(repository, repository, access_token_issuance, domain_event_dispatcher)


def get_own_profile_editor(tenant_database_session: TenantDatabaseSession) -> OwnProfileEditor:
    repository = SqlAlchemyUserAccountRepository(tenant_database_session)
    return OwnProfileEditor(repository, repository)


def get_password_change(
    tenant_database_session: TenantDatabaseSession,
    access_token_issuance: AccessTokenIssuance = Depends(get_access_token_issuance),
) -> PasswordChange:
    repository = SqlAlchemyUserAccountRepository(tenant_database_session)
    return PasswordChange(repository, repository, access_token_issuance)


def get_employee_account_management(
    request: Request,
    tenant_database_session: TenantDatabaseSession,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
    invitation_token_issuance: PasswordResetTokenIssuance = Depends(get_employee_invitation_token_issuance),
) -> EmployeeAccountManagement:
    repository = SqlAlchemyUserAccountRepository(tenant_database_session)
    settings = request.app.state.settings
    return EmployeeAccountManagement(
        repository,
        repository,
        repository,
        SqlAlchemyDepartmentRepository(tenant_database_session),
        SqlAlchemyRoleRepository(tenant_database_session),
        invitation_token_issuance,
        domain_event_dispatcher,
        lambda token: settings.employee_set_password_url(tenant.tenant_slug, token),
        subscription_limit_enforcement=subscription_limit_enforcement_for(tenant_database_session),
        plan_limit=tenant.subscription_plan_limit,
    )


class NoUnclosedAssignedComplaintsUntilSprint5:
    """Sprint 1 stub of `UnclosedAssignedComplaintCounter` (FR-06): complaints arrive in Sprint 3 and their
    assignment in Sprint 5, so no employee has an unclosed assigned complaint yet. Sprint 5 puts back
    `SqlAlchemyComplaintRecordRepository` here."""

    def count_unclosed_complaints_assigned_to(self, employee_account_id: UUID) -> int:
        return 0


def get_employee_account_activation(
    tenant_database_session: TenantDatabaseSession,
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    domain_event_dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> EmployeeAccountActivation:
    return EmployeeAccountActivation(
        SqlAlchemyUserAccountRepository(tenant_database_session),
        NoUnclosedAssignedComplaintsUntilSprint5(),
        SqlAlchemyPermissionDelegationRepository(tenant_database_session),
        domain_event_dispatcher,
        subscription_limit_enforcement=subscription_limit_enforcement_for(tenant_database_session),
        plan_limit=tenant.subscription_plan_limit,
    )
