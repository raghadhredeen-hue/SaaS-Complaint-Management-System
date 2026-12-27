"""Database Middleware (ADR-005): dynamic connection injection, the unit of work on the resolved tenant's database.

`tenant_unit_of_work` is the only place that opens, commits and rolls back a tenant session, and that runs
the after-commit subscribers. `tenant_database_session_dependency` makes the FastAPI dependency that injects
the session of the tenant a resolver returns. The middleware imports nothing of Core Service: Core Service
gives it its Tenant Resolver and its domain event dispatcher (`core_service.repositories.tenant_database_session`).
HTTP requests use it through that dependency; the AI result consumer and the recovery job use
`tenant_unit_of_work` directly.

The dependency is declared with `scope="function"` by Core Service. With FastAPI's default scope the code
after `yield` runs after the response has been sent, so a request could answer 201 for a change whose
commit then fails. Every route asks for the session through that one alias, so there is one session per
request.
"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Protocol

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from connection_pooler import ConnectionPooler, TenantDatabase


class AfterCommitDispatcher(Protocol):
    """The dispatcher of one unit of work: what it queued runs only after the commit (ADR-007)."""

    def run_after_commit_subscribers(self) -> None: ...

    def discard_after_commit_subscribers(self) -> None: ...


UnitDispatcherFactory = Callable[[Session, Any], AfterCommitDispatcher]


@dataclass(frozen=True, slots=True)
class TenantUnitOfWork:
    session: Session
    domain_event_dispatcher: Any  # the dispatcher the factory built for this unit of work


@contextmanager
def tenant_unit_of_work(
    connection_pooler: ConnectionPooler,
    tenant: TenantDatabase,
    build_unit_dispatcher: UnitDispatcherFactory,
) -> Iterator[TenantUnitOfWork]:
    session = connection_pooler.session_for_tenant(tenant)
    dispatcher = build_unit_dispatcher(session, tenant)
    try:
        yield TenantUnitOfWork(session, dispatcher)
        session.commit()
    except BaseException:
        session.rollback()
        dispatcher.discard_after_commit_subscribers()
        raise
    else:
        dispatcher.run_after_commit_subscribers()
    finally:
        session.close()


def tenant_database_session_dependency(resolve_tenant: Callable[..., Any]) -> Callable[..., Iterator[Session]]:
    """The FastAPI dependency that injects the session of the tenant `resolve_tenant` returns.

    It reads `connection_pooler` and `build_unit_dispatcher` from `app.state`, and keeps the unit's
    dispatcher in `request.state.domain_event_dispatcher` for the other dependencies of the same request.
    """

    def get_tenant_database_session(request: Request, tenant: Any = Depends(resolve_tenant)) -> Iterator[Session]:
        state = request.app.state
        with tenant_unit_of_work(state.connection_pooler, tenant, state.build_unit_dispatcher) as unit:
            request.state.domain_event_dispatcher = unit.domain_event_dispatcher
            yield unit.session

    return get_tenant_database_session
