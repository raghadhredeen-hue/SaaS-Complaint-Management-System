"""`BackgroundProcessRuntime`: the shared objects of the processes without HTTP (consumer, recovery job, email relay, CLI tools).

They open tenant units of work exactly like HTTP requests do (same Connection
Pooler, same domain event reactions), so a status change or a routing made by
a background process behaves the same as one made through the API.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from connection_pooler import ConnectionPooler

from core_service.application_factory import domain_event_subscriptions_factory, integration_event_publisher_for
from core_service.application_settings import ApplicationSettings
from core_service.repositories.directory_db.tenant_directory_repository import SqlAlchemyTenantDirectoryRepository
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus
from core_service.repositories.tenant_database_session import (
    DomainEventSubscriptionsFactory,
    TenantUnitOfWork,
    tenant_unit_of_work,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import TenantResolver


@dataclass
class BackgroundProcessRuntime:
    settings: ApplicationSettings
    directory_session_factory: sessionmaker[Session]
    connection_pooler: ConnectionPooler
    build_domain_event_subscriptions: DomainEventSubscriptionsFactory

    @classmethod
    def from_settings(cls, settings: ApplicationSettings) -> "BackgroundProcessRuntime":
        return cls(
            settings=settings,
            directory_session_factory=sessionmaker(create_engine(settings.directory_database_url), expire_on_commit=False),
            connection_pooler=ConnectionPooler(settings.tenant_database_url_template, settings.maximum_open_tenant_engines),
            build_domain_event_subscriptions=domain_event_subscriptions_factory(
                settings, integration_event_publisher_for(settings)
            ),
        )

    def active_tenants(self) -> list[ResolvedTenant]:
        with self.directory_session_factory() as directory_session:
            entries = SqlAlchemyTenantDirectoryRepository(directory_session).list_tenants()
        return [
            ResolvedTenant(entry.tenant_id, entry.tenant_slug, entry.database_name, entry.display_name)
            for entry in entries
            if entry.access_status is TenantAccessStatus.ACTIVE
        ]

    def resolve_tenant(self, tenant_id: UUID) -> ResolvedTenant:
        with self.directory_session_factory() as directory_session:
            return TenantResolver(SqlAlchemyTenantDirectoryRepository(directory_session)).resolve(
                tenant_slug=None, tenant_id=tenant_id
            )

    @contextmanager
    def unit_of_work_for(self, tenant: ResolvedTenant) -> Iterator[TenantUnitOfWork]:
        with tenant_unit_of_work(self.connection_pooler, tenant, self.build_domain_event_subscriptions) as unit:
            yield unit
