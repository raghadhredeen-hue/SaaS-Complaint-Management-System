"""Connection Pooler (ADR-005): one SQLAlchemy engine, with a small pool, per active tenant database.

Engines are kept in least-recently-used order. When more than
`maximum_open_engines` tenants are active, the engine of the tenant idle the
longest is disposed, so memory and connections do not grow with the number
of tenants (D12). HTTP requests, the AI result consumer and the command-line
tools all open tenant sessions here.

The pooler needs only a tenant's database name (`TenantDatabase`), so it imports nothing of
Core Service: Core Service passes its `ResolvedTenant`.
"""

import threading
from collections import OrderedDict
from typing import Protocol

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session


class TenantDatabase(Protocol):
    """What the pooler needs of a tenant: the name of its own database."""

    @property
    def database_name(self) -> str: ...


class ConnectionPooler:
    def __init__(self, tenant_database_url_template: str, maximum_open_engines: int, pool_size: int = 5) -> None:
        if "{database_name}" not in tenant_database_url_template:
            raise ValueError("TENANT_DATABASE_URL_TEMPLATE must contain {database_name}.")
        self._tenant_database_url_template = tenant_database_url_template
        self._maximum_open_engines = maximum_open_engines
        self._pool_size = pool_size
        self._engines: OrderedDict[str, Engine] = OrderedDict()
        self._lock = threading.Lock()

    def tenant_database_url(self, database_name: str) -> str:
        return self._tenant_database_url_template.format(database_name=database_name)

    def session_for_tenant(self, tenant: TenantDatabase) -> Session:
        return Session(bind=self._engine_for(tenant.database_name), expire_on_commit=False)

    def open_engine_count(self) -> int:
        return len(self._engines)

    def dispose_engine_of(self, database_name: str) -> None:
        """Closes the pool of one database (before it is dropped, when its provisioning failed)."""
        with self._lock:
            engine = self._engines.pop(database_name, None)
        if engine is not None:
            engine.dispose()

    def dispose_every_engine(self) -> None:
        with self._lock:
            for engine in self._engines.values():
                engine.dispose()
            self._engines.clear()

    def _engine_for(self, database_name: str) -> Engine:
        with self._lock:
            engine = self._engines.get(database_name)
            if engine is not None:
                self._engines.move_to_end(database_name)
                return engine
            engine = create_engine(
                self.tenant_database_url(database_name), pool_size=self._pool_size, pool_pre_ping=True
            )
            self._engines[database_name] = engine
            while len(self._engines) > self._maximum_open_engines:
                _, idle_engine = self._engines.popitem(last=False)
                idle_engine.dispose()
            return engine
