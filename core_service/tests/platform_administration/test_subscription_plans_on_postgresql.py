"""Subscription plans in the directory database (FR-02, D11; directory migration 0003; TEST_POSTGRESQL_ADMIN_URL).

1. Migration 0003 adds the starting plan "Basic" (10 active employees, 500 complaints a month,
   the default) and gives it to every tenant that already exists.
2. The database keeps one default plan at most, and refuses to delete a plan tenants are on.
3. A new tenant gets the default plan, and the Tenant Resolver carries the limits of its plan.
"""

from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database


def _migrate(database_url: str, revision: str) -> None:
    from alembic import command
    from alembic.config import Config

    from core_service.tenant_setup.tenant_schema_migration_runner import DIRECTORY_MIGRATIONS_DIRECTORY

    config = Config()
    config.set_main_option("script_location", str(DIRECTORY_MIGRATIONS_DIRECTORY))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, revision)


@pytest.fixture
def directory_session(postgresql_test_cluster):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    engine = create_engine(postgresql_test_cluster.directory_database_url)
    with Session(engine) as session:
        yield session
        session.rollback()
    engine.dispose()


def test_migration_0003_gives_every_existing_tenant_the_default_basic_plan(postgresql_test_cluster) -> None:
    from sqlalchemy import create_engine, text

    database_url = postgresql_test_cluster.create_database(f"test_directory_0003_{uuid4().hex[:8]}")
    _migrate(database_url, "0002")
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            connection.execute(text(
                "INSERT INTO tenants (tenant_id, tenant_slug, display_name, database_name, access_status) "
                "VALUES (:id, 'old-tenant', 'Old tenant', 'tenant_old_tenant', 'active')"
            ), {"id": uuid4()})
        _migrate(database_url, "head")
        with engine.connect() as connection:
            plans = connection.execute(text(
                "SELECT name_ar, name_en, max_active_employee_accounts, max_complaints_per_month, is_default "
                "FROM subscription_plans"
            )).all()
            tenant_plan = connection.execute(text(
                "SELECT p.name_en FROM tenants t JOIN subscription_plans p USING (subscription_plan_id)"
            )).scalar_one()
    finally:
        engine.dispose()
    assert plans == [("الأساسية", "Basic", 10, 500, True)]
    assert tenant_plan == "Basic"


def test_a_second_default_plan_is_refused_by_the_database(directory_session) -> None:
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        directory_session.execute(text(
            "INSERT INTO subscription_plans (subscription_plan_id, name_ar, name_en, is_default) "
            "VALUES (:id, 'ثانية', 'Second', true)"
        ), {"id": uuid4()})
        directory_session.flush()


def test_a_plan_with_tenants_cannot_be_deleted_by_the_database(directory_session, provisioned_tenant_database_urls) -> None:
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        directory_session.execute(text("DELETE FROM subscription_plans WHERE is_default"))
        directory_session.flush()


def test_a_new_tenant_gets_the_default_plan_and_the_resolver_carries_its_limits(
    directory_session, postgresql_test_cluster
) -> None:
    from sqlalchemy import text

    from core_service.subscription_limits.subscription_plan import SubscriptionPlanLimit
    from core_service.repositories.directory_db.tenant_directory_repository import SqlAlchemyTenantDirectoryRepository
    from core_service.tenant_resolver.tenant_resolver import TenantResolver
    from core_service.tests.database_fixtures.isolated_tenant_databases import provision_test_tenants

    new_tenant = provision_test_tenants(postgresql_test_cluster, 1)[0]
    default_plan_id, employees, complaints = directory_session.execute(text(
        "SELECT subscription_plan_id, max_active_employee_accounts, max_complaints_per_month "
        "FROM subscription_plans WHERE is_default"
    )).one()
    repository = SqlAlchemyTenantDirectoryRepository(directory_session)
    assert repository.find_tenant_by_id(new_tenant.tenant_id).subscription_plan_id == default_plan_id
    resolved = TenantResolver(repository).resolve(tenant_slug=new_tenant.tenant_slug, tenant_id=None)
    assert resolved.subscription_plan_limit == SubscriptionPlanLimit(employees, complaints)
