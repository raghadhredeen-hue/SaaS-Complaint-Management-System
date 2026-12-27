"""Runs the Alembic migrations: on one tenant database, on every tenant database, or on the directory database.

`migrate_every_tenant_database` goes through the tenants one by one, keeps going
when one fails, and reports which ones failed, so a single broken database does
not block the others (D12). A step given as `before_upgrade` runs for each tenant
first (the copy of the complaint form to the Document Database, before migration
0024 drops it); when it fails, that tenant's database is not upgraded.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from alembic import command
from alembic.config import Config

from connection_pooler import ConnectionPooler

from core_service.repositories.directory_db.tenant_directory_repository import TenantDirectoryReader
from core_service.tenant_resolver.tenant_directory_entry import TenantDirectoryEntry

logger = logging.getLogger(__name__)

DATA_LAYER_DIRECTORY = Path(__file__).resolve().parents[2] / "data_layer"  # next to core_service in the repository
TENANT_MIGRATIONS_DIRECTORY = DATA_LAYER_DIRECTORY / "tenant_n_db"  # one schema for every Tenant_N_DB
DIRECTORY_MIGRATIONS_DIRECTORY = DATA_LAYER_DIRECTORY / "directory_db"


def _upgrade_to(migrations_directory: Path, database_url: str, revision: str = "head") -> None:
    config = Config()
    config.set_main_option("script_location", str(migrations_directory))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, revision)


def upgrade_tenant_database(tenant_database_url: str, revision: str = "head") -> None:
    _upgrade_to(TENANT_MIGRATIONS_DIRECTORY, tenant_database_url, revision)


def upgrade_directory_database(directory_database_url: str) -> None:
    _upgrade_to(DIRECTORY_MIGRATIONS_DIRECTORY, directory_database_url)


@dataclass
class TenantMigrationReport:
    migrated_tenant_slugs: list[str] = field(default_factory=list)
    failed_tenant_slugs: list[str] = field(default_factory=list)


def migrate_every_tenant_database(
    tenant_directory_reader: TenantDirectoryReader,
    connection_pooler: ConnectionPooler,
    before_upgrade: Callable[[TenantDirectoryEntry, str], None] | None = None,
) -> TenantMigrationReport:
    report = TenantMigrationReport()
    for tenant in tenant_directory_reader.list_tenants():
        tenant_database_url = connection_pooler.tenant_database_url(tenant.database_name)
        try:
            if before_upgrade is not None:
                before_upgrade(tenant, tenant_database_url)
            upgrade_tenant_database(tenant_database_url)
        except Exception:
            logger.exception("Migrating the database of tenant %s failed.", tenant.tenant_slug)
            report.failed_tenant_slugs.append(tenant.tenant_slug)
        else:
            report.migrated_tenant_slugs.append(tenant.tenant_slug)
    return report
