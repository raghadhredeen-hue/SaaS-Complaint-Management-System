"""Document Database implementation of the complaint form version reader and writer (FR-09).

One document per version in the tenant's `complaint_form_versions_<slug>` collection, with
the version's fields embedded in it. The collection's indexes keep each version number once
and one published version (`tenant_document_collections.py`).

Two saves at once are serialized by a lock in the tenant's PostgreSQL transaction (the request
holds one anyway); archiving the previous version and adding the new one is one MongoDB
transaction, so a failure never leaves the tenant without its published form.
"""

from collections.abc import Callable
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from core_service.dynamic_form_engine.complaint_form_version import (
    ComplaintFormVersion,
    ComplaintFormVersionStatus,
    definition_of,
    fields_of,
)
from core_service.repositories.dynamic_form_engine.tenant_document_collections import (
    TenantDocumentCollections,
    utc_datetime_of,
    uuid_of,
    uuid_value,
)

# One lock number for publishing in a tenant database (each tenant has its own database, so its own lock).
_PUBLISHING_LOCK = 9_001_001


def postgresql_publishing_lock(session: Session) -> Callable[[], None]:
    """An advisory lock held until the request's transaction ends: it also serializes the very first publication."""

    def lock() -> None:
        session.execute(text("SELECT pg_advisory_xact_lock(:lock)"), {"lock": _PUBLISHING_LOCK})

    return lock


class DocumentComplaintFormVersionRepository:
    def __init__(self, collections: TenantDocumentCollections, lock_publishing: Callable[[], None]) -> None:
        self._versions = collections.complaint_form_versions
        self._run_in_transaction = collections.run_in_transaction
        self._lock_publishing = lock_publishing

    def find_published_complaint_form(self) -> ComplaintFormVersion | None:
        document = self._versions.find_one({"status": ComplaintFormVersionStatus.PUBLISHED.value})
        return _version_from_document(document) if document else None

    def find_complaint_form_version(self, complaint_form_version_id: UUID) -> ComplaintFormVersion | None:
        document = self._versions.find_one({"complaint_form_version_id": uuid_value(complaint_form_version_id)})
        return _version_from_document(document) if document else None

    def lock_complaint_form_for_publishing(self) -> ComplaintFormVersion | None:
        self._lock_publishing()
        return self.find_published_complaint_form()

    def publish_complaint_form_version(self, version: ComplaintFormVersion, archived_version_id: UUID | None) -> None:
        def publish(session) -> None:
            if archived_version_id is not None:
                self._versions.update_one(
                    {"complaint_form_version_id": uuid_value(archived_version_id)},
                    {"$set": {"status": ComplaintFormVersionStatus.ARCHIVED.value}},
                    session=session,
                )
            self._versions.insert_one(_document_of(version), session=session)

        self._run_in_transaction(publish)


def _document_of(version: ComplaintFormVersion) -> dict:
    return {
        "complaint_form_version_id": uuid_value(version.complaint_form_version_id),
        "version_number": version.version_number,
        "status": version.status.value,
        "fields": definition_of(version.fields)["fields"],
        "published_at": version.published_at,
        "published_by_account_id": uuid_value(version.published_by_account_id),
    }


def _version_from_document(document: dict) -> ComplaintFormVersion:
    return ComplaintFormVersion(
        uuid_of(document["complaint_form_version_id"]),
        document["version_number"],
        fields_of({"fields": document["fields"]}),
        ComplaintFormVersionStatus(document["status"]),
        utc_datetime_of(document["published_at"]),
        uuid_of(document["published_by_account_id"]),
    )
