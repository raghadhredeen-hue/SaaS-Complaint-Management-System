"""Wiring of platform administration (DIP): the directory database session of a request, the authenticated
super admin, and the use cases with their SQLAlchemy implementations.

`DirectoryDatabaseSession` is one transaction per request, committed before the response is sent
(`scope="function"`, as `TenantDatabaseSession`).
"""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from core_service.authentication.access_token_dependency import (
    bearer_token_of,
    get_access_token_issuance,
)
from core_service.authentication.authentication_domain_errors import AuthenticationRequired
from core_service.authentication.login_attempt_limit import LoginAttemptLimit
from core_service.authentication.super_admin_account import SuperAdminAccount
from core_service.authentication.super_admin_login import SuperAdminLogin
from core_service.email_delivery.email_template_rendering import EmailTemplateRendering
from core_service.notifications_and_audit.notification_email_composition import (
    NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY,
    NotificationEmailQueuing,
)
from core_service.platform_administration.platform_setup import PlatformSetup
from core_service.platform_administration.subscription_plan_management import SubscriptionPlanManagement
from core_service.platform_administration.tenant_account_management import TenantAccountManagement
from core_service.repositories.authentication.failed_login_repository import SqlAlchemyFailedLoginRecords
from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
from core_service.repositories.directory_db.directory_database_tables import (
    FailedSuperAdminLoginRow,
    PlatformEmailNotificationDeliveryRow,
)
from core_service.repositories.directory_db.platform_audit_log_repository import SqlAlchemyPlatformAuditLogRepository
from core_service.repositories.directory_db.subscription_plan_repository import SqlAlchemySubscriptionPlanRepository
from core_service.repositories.directory_db.super_admin_account_repository import SqlAlchemySuperAdminAccountRepository
from core_service.repositories.directory_db.tenant_directory_repository import SqlAlchemyTenantDirectoryRepository
from core_service.repositories.notifications_and_audit.email_notification_delivery_repository import (
    SqlAlchemyEmailNotificationDeliveryRepository,
)
from core_service.repositories.platform_administration.platform_dashboard_query import (
    PlatformDashboardQuery,
    count_tenant_complaints,
)
from core_service.repositories.tenant_database_session import tenant_unit_of_work
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_directory_entry import TenantDirectoryEntry
from core_service.tenant_setup.tenant_database_provisioning import TenantDatabaseProvisioning


def get_directory_database_session(request: Request) -> Iterator[Session]:
    with request.app.state.directory_session_factory() as session, session.begin():
        yield session


DirectoryDatabaseSession = Annotated[Session, Depends(get_directory_database_session, scope="function")]


def get_authenticated_super_admin(request: Request, directory_database_session: DirectoryDatabaseSession) -> SuperAdminAccount:
    """The super admin of the platform token. A tenant's token, an expired one or an older password version: 401."""
    access_token = bearer_token_of(request)
    if access_token is None:
        raise AuthenticationRequired()
    claims = get_access_token_issuance(request).verify_platform_access_token(access_token)
    account = SqlAlchemySuperAdminAccountRepository(directory_database_session).find_super_admin_account(
        claims.super_admin_account_id
    )
    if account is None or account.password_version != claims.password_version:
        raise AuthenticationRequired()
    return account


def get_platform_setup(request: Request, directory_database_session: DirectoryDatabaseSession) -> PlatformSetup:
    repository = SqlAlchemySuperAdminAccountRepository(directory_database_session)
    return PlatformSetup(
        repository, repository, get_access_token_issuance(request), SqlAlchemyPlatformAuditLogRepository(directory_database_session)
    )


def get_subscription_plan_management(directory_database_session: DirectoryDatabaseSession) -> SubscriptionPlanManagement:
    return SubscriptionPlanManagement(
        SqlAlchemySubscriptionPlanRepository(directory_database_session),
        SqlAlchemyPlatformAuditLogRepository(directory_database_session),
    )


def get_platform_dashboard_query(request: Request, directory_database_session: DirectoryDatabaseSession) -> PlatformDashboardQuery:
    connection_pooler = request.app.state.connection_pooler

    def count_complaints_of(entry: TenantDirectoryEntry) -> int:
        session = connection_pooler.session_for_tenant(
            ResolvedTenant(entry.tenant_id, entry.tenant_slug, entry.database_name, entry.display_name)
        )
        try:
            return count_tenant_complaints(session)
        finally:
            session.close()

    return PlatformDashboardQuery(SqlAlchemyTenantDirectoryRepository(directory_database_session), count_complaints_of)


def get_super_admin_login(request: Request, directory_database_session: DirectoryDatabaseSession) -> SuperAdminLogin:
    """The failed logins are counted in their own sessions on the directory database (`login_attempt_limit.py`)."""
    failed_logins = SqlAlchemyFailedLoginRecords(request.app.state.directory_session_factory, FailedSuperAdminLoginRow)
    return SuperAdminLogin(
        SqlAlchemySuperAdminAccountRepository(directory_database_session),
        get_access_token_issuance(request),
        LoginAttemptLimit(failed_logins),
    )


def _no_database_can_be_dropped(database_name: str) -> None:
    raise RuntimeError(f"No POSTGRESQL_ADMIN_URL: the database {database_name} stays.")


def get_tenant_account_management(request: Request, directory_database_session: DirectoryDatabaseSession) -> TenantAccountManagement:
    state = request.app.state
    settings = state.settings
    provisioner = (
        TenantDatabaseProvisioning(
            settings.postgresql_admin_url,
            state.connection_pooler,
            state.build_domain_event_subscriptions,
            settings.tenant_file_storage_directory,
        )
        if settings.postgresql_admin_url
        else None
    )
    return TenantAccountManagement(
        SqlAlchemyTenantDirectoryRepository(directory_database_session),
        provisioner,
        lambda tenant: tenant_unit_of_work(state.connection_pooler, tenant, state.build_domain_event_subscriptions),
        SqlAlchemyUserAccountRepository,
        state.employee_invitation_token_issuance,
        settings.tenant_admin_set_password_url,
        SqlAlchemySubscriptionPlanRepository(directory_database_session),
        SqlAlchemyPlatformAuditLogRepository(directory_database_session),
        NotificationEmailQueuing(
            SqlAlchemyEmailNotificationDeliveryRepository(directory_database_session, PlatformEmailNotificationDeliveryRow),
            EmailTemplateRendering([NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY]),
        ),
        SqlAlchemyUserAccountRepository,
        provisioner.drop_tenant_database if provisioner else _no_database_can_be_dropped,
    )
