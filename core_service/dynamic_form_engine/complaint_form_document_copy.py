"""Copies a tenant's complaint form from its PostgreSQL database to the Document Database (FR-09, migration 0024).

Before migration 0024 the form versions were rows of `complaint_form_versions` and the answers
were `complaints.form_version_id` and `complaints.form_answers`. `make migrate-all-tenant-databases`
runs this for each tenant before the migration drops them. It reads with plain SQL (the tables
are no longer mapped), writes by id with upserts, so a second run copies the same documents
again without duplicates, and does nothing once the table is gone.
"""

from sqlalchemy import Engine, inspect, text

from core_service.repositories.dynamic_form_engine.tenant_document_collections import (
    TenantDocumentCollections,
    uuid_value,
)


def copy_complaint_forms_to_document_database(
    tenant_database_engine: Engine, collections: TenantDocumentCollections
) -> tuple[int, int]:
    """The number of form versions and of answered complaints copied; (0, 0) after migration 0024."""
    if not inspect(tenant_database_engine).has_table("complaint_form_versions"):
        return 0, 0
    with tenant_database_engine.connect() as connection:
        versions = connection.execute(text(
            "SELECT complaint_form_version_id, version_number, status::text AS status, definition, published_at, "
            "published_by_account_id FROM complaint_form_versions ORDER BY version_number"
        )).mappings().all()
        answers = connection.execute(text(
            "SELECT complaint_id, form_version_id, form_answers FROM complaints WHERE form_version_id IS NOT NULL"
        )).mappings().all()
    for row in versions:
        collections.complaint_form_versions.replace_one(
            {"complaint_form_version_id": uuid_value(row["complaint_form_version_id"])},
            {
                "complaint_form_version_id": uuid_value(row["complaint_form_version_id"]),
                "version_number": row["version_number"],
                "status": row["status"],
                "fields": row["definition"]["fields"],
                "published_at": row["published_at"],
                "published_by_account_id": uuid_value(row["published_by_account_id"]),
            },
            upsert=True,
        )
    for row in answers:
        collections.complaint_form_answers.replace_one(
            {"complaint_id": uuid_value(row["complaint_id"])},
            {
                "complaint_id": uuid_value(row["complaint_id"]),
                "form_version_id": uuid_value(row["form_version_id"]),
                "answers": dict(row["form_answers"] or {}),
            },
            upsert=True,
        )
    return len(versions), len(answers)
