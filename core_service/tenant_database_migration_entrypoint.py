"""CLI: migrates the directory database, then every tenant database (`make migrate-all-tenant-databases`).

Sprint 1: the copy of a tenant's complaint form to the Document Database before migration 0024 returns with
the complaint form (Sprint 3); a Sprint 1 database has no form to copy, so no DOCUMENT_DATABASE_URL is needed.
"""

import logging
import sys

from core_service.application_settings import ApplicationSettings
from core_service.background_process_runtime import BackgroundProcessRuntime
from core_service.repositories.directory_db.tenant_directory_repository import SqlAlchemyTenantDirectoryRepository
from core_service.tenant_setup.tenant_schema_migration_runner import (
    migrate_every_tenant_database,
    upgrade_directory_database,
)

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = ApplicationSettings.from_environment()
    upgrade_directory_database(settings.directory_database_url)
    runtime = BackgroundProcessRuntime.from_settings(settings)
    with runtime.directory_session_factory() as directory_session:
        report = migrate_every_tenant_database(
            SqlAlchemyTenantDirectoryRepository(directory_session), runtime.connection_pooler,
        )
    print(f"migrated: {report.migrated_tenant_slugs}\nfailed: {report.failed_tenant_slugs}")
    sys.exit(1 if report.failed_tenant_slugs else 0)


if __name__ == "__main__":
    main()
