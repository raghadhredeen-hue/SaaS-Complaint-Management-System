"""How the repositories get their tenant session: the Database Middleware with the Tenant Resolver (ADR-005).

The Database Middleware (`database_middleware`, outside Core Service) knows nothing of Core Service. This
module gives it the Tenant Resolver's dependencies and Core Service's domain event dispatcher, and keeps the
names every route and process uses:
- `TenantDatabaseSession`: the session of the tenant the request names (token or X-Tenant-Slug);
- `PathTenantDatabaseSession`: the session of the tenant a public address names in its path (reading only);
- `tenant_unit_of_work`: the same unit of work for the processes without HTTP.
"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from connection_pooler import ConnectionPooler
from database_middleware import TenantUnitOfWork, tenant_database_session_dependency
from database_middleware import tenant_unit_of_work as open_tenant_unit_of_work

from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_path_tenant, resolve_request_tenant

DomainEventSubscriptionsFactory = Callable[[Session, ResolvedTenant], DomainEventSubscriptions]


def unit_dispatcher_factory(
    build_domain_event_subscriptions: DomainEventSubscriptionsFactory,
) -> Callable[[Session, ResolvedTenant], DomainEventDispatcher]:
    """One `DomainEventDispatcher` per unit of work, over the subscriptions of that session (ADR-007)."""

    def build_unit_dispatcher(session: Session, tenant: ResolvedTenant) -> DomainEventDispatcher:
        return DomainEventDispatcher(build_domain_event_subscriptions(session, tenant))

    return build_unit_dispatcher


@contextmanager
def tenant_unit_of_work(
    connection_pooler: ConnectionPooler,
    tenant: ResolvedTenant,
    build_domain_event_subscriptions: DomainEventSubscriptionsFactory,
) -> Iterator[TenantUnitOfWork]:
    with open_tenant_unit_of_work(
        connection_pooler, tenant, unit_dispatcher_factory(build_domain_event_subscriptions)
    ) as unit:
        yield unit


get_tenant_database_session = tenant_database_session_dependency(resolve_request_tenant)
TenantDatabaseSession = Annotated[Session, Depends(get_tenant_database_session, scope="function")]

get_path_tenant_database_session = tenant_database_session_dependency(resolve_path_tenant)
PathTenantDatabaseSession = Annotated[Session, Depends(get_path_tenant_database_session, scope="function")]


def get_domain_event_dispatcher(request: Request, _session: TenantDatabaseSession) -> DomainEventDispatcher:
    """The dispatcher of the same unit of work as the request's session."""
    return request.state.domain_event_dispatcher
