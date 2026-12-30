"""`create_app()`: builds the Core Service HTTP application (the only HTTP API, ADR-003).

It is the only place that:
- lists the routers (`API_ROUTERS`, mounted under `/api/v1`);
- creates the shared objects (directory sessions, Connection Pooler, token issuance);
- decides which implementations are used (broker or not);
- builds the domain event reactions of each unit of work.
Tests pass their own publisher instead of the configured one. The HTTP
application never sends an email: it queues them in the outbox, and
`email_notification_delivery_entrypoint.py` sends them.

Sprint 5 (complaint handling): the routers of Sprints 1 to 4 with handling a complaint (assignment, status, resolution,
internal comments, due dates, escalation), and the message broker that sends complaints to the AI Microservice. The
complaints' emails and the audit log page return with Sprint 6.
"""

import logging
from collections.abc import Iterable
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from connection_pooler import ConnectionPooler
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from core_service.application_settings import ApplicationSettings
from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.authentication_routes import authentication_router
from core_service.authentication.password_reset_token_issuance import PasswordResetTokenIssuance
from core_service.authentication.roles_and_permissions.role_routes import role_router
from core_service.authentication.user_accounts.employee_account_management import (
    EMPLOYEE_INVITATION_LINK_LIFETIME,
)
from message_broker import (
    DisabledIntegrationEventPublisher,
    IntegrationEventPublisher,
    RabbitMqIntegrationEventPublisher,
)
from core_service.authentication.permission_delegations.permission_delegation_routes import (
    permission_delegation_router,
)
from core_service.authentication.user_accounts.user_account_routes import user_account_router
from core_service.complaint_api.complaint_api_routes import complaint_api_router
from core_service.complaint_api.domain_error_http_mapping import register_domain_error_responses
from core_service.complaint_lifecycle.complaint_due_date_management import ComplaintDueDateManagement
from core_service.complaint_lifecycle.complaint_lifecycle_routes import complaint_lifecycle_router
from core_service.complaint_lifecycle.reopened_complaint_unassignment import ReopenedComplaintUnassignment
from core_service.complaint_search_and_reporting.complaint_search_and_reporting_routes import (
    complaint_search_and_reporting_router,
)
from core_service.email_delivery.email_template_rendering import EmailTemplateRendering
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventSubscriptions,
    FollowUpEventDispatch,
)
from core_service.event_publisher_consumer.domain_event_subscriptions import register_every_domain_event_subscriber
from core_service.notifications_and_audit.audit_log_recording import AuditLogRecorder
from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
from core_service.repositories.complaint_lifecycle.complaint_record_repository import (
    SqlAlchemyComplaintRecordRepository,
)
from core_service.repositories.dynamic_form_engine.complaint_form_answers_repository import (
    DocumentComplaintFormAnswersRepository,
)
from core_service.repositories.notifications_and_audit.audit_log_repository import SqlAlchemyAuditLogRepository
from core_service.notifications_and_audit.notification_email_composition import (
    NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY,
    CustomerRegistrationEmailNotifier,
    EmployeeInvitationEmailNotifier,
    NotificationEmailQueuing,
    PasswordResetEmailNotifier,
    TenantAdminInvitationEmailNotifier,
    TenantApprovalEmailNotifier,
)
from core_service.platform_administration.platform_administration_routes import platform_administration_router
from core_service.repositories.notifications_and_audit.email_notification_delivery_repository import (
    SqlAlchemyEmailNotificationDeliveryRepository,
)
from core_service.repositories.tenant_database_session import DomainEventSubscriptionsFactory, unit_dispatcher_factory
from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository
from core_service.repositories.tenant_setup.tenant_branding_repository import SqlAlchemyTenantBrandingRepository
from core_service.repositories.tenant_setup.tenant_profile_repository import SqlAlchemyTenantProfileRepository
from core_service.repositories.dynamic_form_engine.tenant_document_collections import (
    TenantDocumentDatabase,
    tenant_document_database_for,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_file_storage.tenant_file_storage_dependencies import tenant_file_storage_for
from core_service.tenant_setup.public_tenant_branding import public_tenant_branding_of
from core_service.tenant_setup.tenant_branding import TENANT_LOGO_ROUTE
from core_service.tenant_setup.tenant_setup_routes import tenant_setup_router

logger = logging.getLogger(__name__)

API_PREFIX = "/api/v1"
API_ROUTERS: tuple[APIRouter, ...] = (
    authentication_router,
    user_account_router,
    role_router,
    permission_delegation_router,
    tenant_setup_router,
    complaint_api_router,
    complaint_search_and_reporting_router,
    complaint_lifecycle_router,
    platform_administration_router,
)


def include_api_routers(application: FastAPI, routers: Iterable[APIRouter] = API_ROUTERS) -> None:
    for router in routers:
        application.include_router(router, prefix=API_PREFIX)


def integration_event_publisher_for(settings: ApplicationSettings) -> IntegrationEventPublisher:
    if settings.message_broker_url:
        return RabbitMqIntegrationEventPublisher(settings.message_broker_url)
    logger.warning("MESSAGE_BROKER_URL is not set: complaints will not be sent to the AI Microservice.")
    return DisabledIntegrationEventPublisher()


def domain_event_subscriptions_factory(
    settings: ApplicationSettings,
    integration_event_publisher: IntegrationEventPublisher,
    tenant_document_database: TenantDocumentDatabase | None = None,
) -> DomainEventSubscriptionsFactory:
    """Without `tenant_document_database` (the processes that submit no complaint) the form answers are not stored."""
    email_template_rendering = EmailTemplateRendering([NOTIFICATION_EMAIL_TEMPLATES_DIRECTORY])

    def build_domain_event_subscriptions(session: Session, tenant: ResolvedTenant) -> DomainEventSubscriptions:
        """Every reaction uses the unit of work's session, so it writes in the same transaction as the change."""

        def tenant_logo_url() -> str | None:
            """The logo's absolute address, on the organization's own portal address (its emails show it)."""
            logo = SqlAlchemyTenantBrandingRepository(session).get_tenant_branding().branding.logo
            if logo is None:
                return None
            path = TENANT_LOGO_ROUTE.format(tenant_slug=tenant.tenant_slug, logo_id=logo.logo_id)
            return settings.tenant_api_url(tenant.tenant_slug, API_PREFIX + path)

        queuing = NotificationEmailQueuing(
            SqlAlchemyEmailNotificationDeliveryRepository(session), email_template_rendering, tenant_logo_url=tenant_logo_url
        )

        def organization_name_in(language: str) -> str:
            profile = SqlAlchemyTenantProfileRepository(session).get_tenant_profile().profile
            return public_tenant_branding_of(profile, tenant.display_name).organization_name_in(language)

        complaint_records = SqlAlchemyComplaintRecordRepository(session)

        def tenant_time_zone() -> str:
            return SqlAlchemyTenantProfileRepository(session).get_tenant_profile().profile.time_zone

        subscriptions = DomainEventSubscriptions()
        answers_writer = (
            DocumentComplaintFormAnswersRepository(tenant_document_database.collections_for(tenant.tenant_slug))
            if tenant_document_database is not None
            else None
        )
        return register_every_domain_event_subscriber(
            subscriptions,
            password_reset_link_notifier=PasswordResetEmailNotifier(queuing),
            customer_registration_notifier=CustomerRegistrationEmailNotifier(
                queuing, organization_name_in, settings.customer_portal_url(tenant.tenant_slug)
            ),
            employee_invitation_notifier=EmployeeInvitationEmailNotifier(queuing, organization_name_in),
            tenant_admin_invitation_notifier=TenantAdminInvitationEmailNotifier(
                queuing, organization_name_in, tenant.tenant_slug
            ),
            tenant_approval_notifier=TenantApprovalEmailNotifier(
                SqlAlchemyUserAccountRepository(session), queuing, organization_name_in, tenant.tenant_slug,
                settings.tenant_login_url(tenant.tenant_slug),
            ),
            audit_log_recorder=AuditLogRecorder(SqlAlchemyAuditLogRepository(session)),
            tenant_file_storage=tenant_file_storage_for(settings, tenant),
            complaint_form_answers_writer=answers_writer,
            integration_event_publisher=integration_event_publisher,
            complaint_due_date_management=ComplaintDueDateManagement(
                complaint_records, SqlAlchemyPriorityLevelRepository(session), tenant_time_zone,
                FollowUpEventDispatch(subscriptions),
            ),
            reopened_complaint_unassignment=ReopenedComplaintUnassignment(
                complaint_records, SqlAlchemyUserAccountRepository(session), complaint_records,
                FollowUpEventDispatch(subscriptions),
            ),
        )

    return build_domain_event_subscriptions


def create_app(
    settings: ApplicationSettings | None = None,
    *,
    integration_event_publisher: IntegrationEventPublisher | None = None,
    tenant_document_database: TenantDocumentDatabase | None = None,
) -> FastAPI:
    """`tenant_document_database` replaces the MongoDB of DOCUMENT_DATABASE_URL (the tests give an in-memory one)."""
    settings = settings or ApplicationSettings.from_environment()
    directory_engine = create_engine(settings.directory_database_url, pool_pre_ping=True)
    connection_pooler = ConnectionPooler(settings.tenant_database_url_template, settings.maximum_open_tenant_engines)
    document_database = tenant_document_database or tenant_document_database_for(
        settings.required_document_database_url(), settings.document_database_name
    )

    @asynccontextmanager
    async def lifespan(_application: FastAPI):
        yield
        connection_pooler.dispose_every_engine()
        directory_engine.dispose()
        if tenant_document_database is None:
            document_database.database.client.close()

    application = FastAPI(title="Complaint Management System - Core Service", version="0.1.0", lifespan=lifespan)
    state = application.state
    state.settings = settings
    state.access_token_issuance = AccessTokenIssuance(settings.access_token_signing_key, settings.access_token_lifetime)
    state.password_reset_token_issuance = PasswordResetTokenIssuance(settings.access_token_signing_key)
    state.employee_invitation_token_issuance = PasswordResetTokenIssuance(
        settings.access_token_signing_key, EMPLOYEE_INVITATION_LINK_LIFETIME
    )
    state.directory_session_factory = sessionmaker(directory_engine, expire_on_commit=False)
    state.connection_pooler = connection_pooler
    state.tenant_document_database = document_database
    state.build_domain_event_subscriptions = domain_event_subscriptions_factory(
        settings, integration_event_publisher or integration_event_publisher_for(settings), document_database
    )
    state.build_unit_dispatcher = unit_dispatcher_factory(state.build_domain_event_subscriptions)

    include_api_routers(application)
    register_domain_error_responses(application)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_allowed_origins),
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type", "X-Tenant-Slug"],
    )
    return application
