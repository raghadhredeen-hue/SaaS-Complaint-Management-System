"""CLI: migrates the directory database, then every tenant database (`make migrate-all-tenant-databases`).

Before a tenant's database is upgraded, its complaint form (versions and answers) is copied to the
Document Database (FR-09), because migration 0024 drops it from PostgreSQL. DOCUMENT_DATABASE_URL is
therefore required here; a tenant whose copy fails is reported and its database is not upgraded.
"""

import logging
import sys

from sqlalchemy import create_engine

from core_service.application_settings import ApplicationSettings
from core_service.background_process_runtime import BackgroundProcessRuntime
from core_service.dynamic_form_engine.complaint_form_document_copy import copy_complaint_forms_to_document_database
from core_service.repositories.directory_db.tenant_directory_repository import SqlAlchemyTenantDirectoryRepository
from core_service.repositories.dynamic_form_engine.tenant_document_collections import (
    TenantDocumentDatabase,
    tenant_document_database_for,
)
from core_service.tenant_resolver.tenant_directory_entry import TenantDirectoryEntry
from core_service.tenant_setup.tenant_schema_migration_runner import (
    migrate_every_tenant_database,
    upgrade_directory_database,
)

logger = logging.getLogger(__name__)


def complaint_form_copy_to(document_database: TenantDocumentDatabase):
    def copy_before_upgrade(tenant: TenantDirectoryEntry, tenant_database_url: str) -> None:
        engine = create_engine(tenant_database_url)
        try:
            versions, answers = copy_complaint_forms_to_document_database(
                engine, document_database.collections_for(tenant.tenant_slug)
            )
        finally:
            engine.dispose()
        if versions or answers:
            logger.info("Tenant %s: %s form versions and %s answered complaints copied to the Document Database.",
                        tenant.tenant_slug, versions, answers)

    return copy_before_upgrade


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = ApplicationSettings.from_environment()
    document_database = tenant_document_database_for(
        settings.required_document_database_url(), settings.document_database_name
    )
    upgrade_directory_database(settings.directory_database_url)
    runtime = BackgroundProcessRuntime.from_settings(settings)
    with runtime.directory_session_factory() as directory_session:
        report = migrate_every_tenant_database(
            SqlAlchemyTenantDirectoryRepository(directory_session), runtime.connection_pooler,
            before_upgrade=complaint_form_copy_to(document_database),
        )
    document_database.database.client.close()
    print(f"migrated: {report.migrated_tenant_slugs}\nfailed: {report.failed_tenant_slugs}")
    sys.exit(1 if report.failed_tenant_slugs else 0)


if __name__ == "__main__":
    main()
