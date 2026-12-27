"""Real PostgreSQL databases for the tests: one directory database and N tenant databases, created and dropped here.

Set TEST_POSTGRESQL_ADMIN_URL to a server where the user may create databases,
for example `postgresql+psycopg://postgres@/postgres?host=/tmp&port=5433`.
Without it, the tests that need PostgreSQL are skipped and the in-memory tests
still run.

The tenant databases are provisioned once per test session with the real
`TenantDatabaseProvisioning` (migrations + default seed), so the tests also
check provisioning. Each test works in a transaction that is rolled back.
"""

import os
from collections.abc import Iterator
from dataclasses import dataclass, field
from uuid import uuid4

import pytest

TEST_POSTGRESQL_ADMIN_URL_VARIABLE = "TEST_POSTGRESQL_ADMIN_URL"
TENANT_DATABASE_COUNT = 3


@dataclass
class PostgresqlTestCluster:
    admin_url: str
    tenant_database_url_template: str
    directory_database_url: str = ""
    created_database_names: list[str] = field(default_factory=list)

    def database_url(self, database_name: str) -> str:
        return self.tenant_database_url_template.format(database_name=database_name)

    def create_database(self, database_name: str) -> str:
        from sqlalchemy import create_engine, text

        engine = create_engine(self.admin_url, isolation_level="AUTOCOMMIT")
        with engine.connect() as connection:
            connection.execute(text(f'CREATE DATABASE "{database_name}"'))
        engine.dispose()
        self.created_database_names.append(database_name)
        return self.database_url(database_name)

    def drop_created_databases(self) -> None:
        from sqlalchemy import create_engine, text

        engine = create_engine(self.admin_url, isolation_level="AUTOCOMMIT")
        with engine.connect() as connection:
            for database_name in self.created_database_names:
                connection.execute(text(f'DROP DATABASE IF EXISTS "{database_name}" WITH (FORCE)'))
        engine.dispose()


def _url_template_from(admin_url: str) -> str:
    """Same server and options as the admin URL, with `{database_name}` as the database."""
    base, _, options = admin_url.partition("?")
    server, _, _ = base.rpartition("/")
    return f"{server}/{{database_name}}" + (f"?{options}" if options else "")


def provision_test_tenants(cluster: PostgresqlTestCluster, count: int):
    """Provisions `count` tenants through the real provisioning; returns their directory entries."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    # Every *_tables.py, as in the processes that provision (they load it through the routers): a mapping names
    # another context's table by string only, and saving a row needs that table known. Without this line a test
    # file run alone fails here, before its first test.
    import core_service.application_factory  # noqa: F401
    from core_service.repositories.directory_db.tenant_directory_repository import SqlAlchemyTenantDirectoryRepository
    from connection_pooler import ConnectionPooler
    from core_service.tenant_setup.tenant_database_provisioning import TenantDatabaseProvisioning

    pooler = ConnectionPooler(cluster.tenant_database_url_template, maximum_open_engines=4)
    provisioning = TenantDatabaseProvisioning(cluster.admin_url, pooler)
    directory_engine = create_engine(cluster.directory_database_url)
    entries = []
    try:
        for _ in range(count):
            with Session(directory_engine) as directory_session, directory_session.begin():
                entry = provisioning.provision_tenant(
                    f"test-{uuid4().hex[:10]}", "Test tenant", SqlAlchemyTenantDirectoryRepository(directory_session)
                )
            cluster.created_database_names.append(entry.database_name)
            entries.append(entry)
    finally:
        pooler.dispose_every_engine()
        directory_engine.dispose()
    return entries


@pytest.fixture(scope="session")
def postgresql_test_cluster() -> Iterator[PostgresqlTestCluster]:
    admin_url = os.environ.get(TEST_POSTGRESQL_ADMIN_URL_VARIABLE)
    if not admin_url:
        pytest.skip(f"{TEST_POSTGRESQL_ADMIN_URL_VARIABLE} is not set.")
    from core_service.tenant_setup.tenant_schema_migration_runner import upgrade_directory_database

    cluster = PostgresqlTestCluster(admin_url, _url_template_from(admin_url))
    try:
        cluster.directory_database_url = cluster.create_database(f"test_directory_{uuid4().hex[:10]}")
        upgrade_directory_database(cluster.directory_database_url)
        yield cluster
    finally:
        cluster.drop_created_databases()


@pytest.fixture(scope="session")
def provisioned_tenant_database_urls(postgresql_test_cluster: PostgresqlTestCluster) -> list[str]:
    return [
        postgresql_test_cluster.database_url(entry.database_name)
        for entry in provision_test_tenants(postgresql_test_cluster, TENANT_DATABASE_COUNT)
    ]


@pytest.fixture
def isolated_tenant_database_sessions(provisioned_tenant_database_urls: list[str]) -> Iterator[list[object]]:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    opened = []
    for database_url in provisioned_tenant_database_urls:
        engine = create_engine(database_url)
        connection = engine.connect()
        transaction = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        opened.append((engine, connection, transaction, session))

    yield [session for *_, session in opened]

    for engine, connection, transaction, session in opened:
        session.close()
        transaction.rollback()
        connection.close()
        engine.dispose()


@pytest.fixture
def tenant_database_session(isolated_tenant_database_sessions: list[object]) -> object:
    return isolated_tenant_database_sessions[0]
