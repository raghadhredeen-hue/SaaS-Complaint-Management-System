"""The shared Document Database (MongoDB) of the complaint form (FR-09): one collection pair per tenant.

Every tenant's form versions and answers are in the same database, in collections named
with the tenant's slug (`tenants.tenant_slug`): `complaint_form_versions_<slug>` and
`complaint_form_answers_<slug>`. A collection fixes no document shape, so each tenant's
fields live in its own form versions. Isolation is by name: a repository only ever gets
the collections of the tenant the request or the message was resolved to.

The indexes of a tenant's collections are created the first time this process uses them,
before any read or write: each form version id and version number once, one published
version, one answers document per complaint.

Publishing a version (archive the previous one, add the new one) runs in one MongoDB
transaction, which needs a replica set (a single node is enough; see deployment/).
"""

import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from bson.binary import Binary, UuidRepresentation
from fastapi import Depends, Request
from pymongo import ASCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant

COMPLAINT_FORM_VERSIONS = "complaint_form_versions"
COMPLAINT_FORM_ANSWERS = "complaint_form_answers"

# Runs the work in one transaction; the work receives the session to pass to every operation.
TransactionRunner = Callable[[Callable[[Any], None]], None]


def tenant_collection_name(collection: str, tenant_slug: str) -> str:
    return f"{collection}_{tenant_slug}"


def uuid_value(value: UUID) -> Binary:
    """A UUID as BSON stores it (binary subtype 4), whatever the client's UUID setting."""
    return Binary.from_uuid(value, UuidRepresentation.STANDARD)


def uuid_of(value: Binary | UUID) -> UUID:
    return value if isinstance(value, UUID) else value.as_uuid(UuidRepresentation.STANDARD)


def utc_datetime_of(value: datetime) -> datetime:
    """MongoDB keeps UTC to the millisecond; the client returns it with its own UTC offset object."""
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


@dataclass(frozen=True, slots=True)
class TenantDocumentCollections:
    tenant_slug: str
    complaint_form_versions: Collection
    complaint_form_answers: Collection
    run_in_transaction: TransactionRunner


class TenantDocumentDatabase:
    def __init__(self, database: Database, run_in_transaction: TransactionRunner) -> None:
        self.database = database
        self._run_in_transaction = run_in_transaction
        self._prepared_tenant_slugs: set[str] = set()
        self._lock = threading.Lock()

    def collections_for(self, tenant_slug: str) -> TenantDocumentCollections:
        collections = TenantDocumentCollections(
            tenant_slug,
            self.database[tenant_collection_name(COMPLAINT_FORM_VERSIONS, tenant_slug)],
            self.database[tenant_collection_name(COMPLAINT_FORM_ANSWERS, tenant_slug)],
            self._run_in_transaction,
        )
        with self._lock:
            if tenant_slug not in self._prepared_tenant_slugs:
                create_tenant_document_indexes(collections)
                self._prepared_tenant_slugs.add(tenant_slug)
        return collections


def create_tenant_document_indexes(collections: TenantDocumentCollections) -> None:
    """Idempotent: an index that exists with the same definition is left as it is."""
    versions = collections.complaint_form_versions
    versions.create_index([("complaint_form_version_id", ASCENDING)], unique=True)
    versions.create_index([("version_number", ASCENDING)], unique=True)
    versions.create_index([("status", ASCENDING)], unique=True, partialFilterExpression={"status": "published"})
    answers = collections.complaint_form_answers
    answers.create_index([("complaint_id", ASCENDING)], unique=True)
    answers.create_index([("form_version_id", ASCENDING)])


def mongodb_transaction_runner(client: MongoClient) -> TransactionRunner:
    def run_in_transaction(work: Callable[[Any], None]) -> None:
        with client.start_session() as session:
            session.with_transaction(lambda transaction_session: work(transaction_session))

    return run_in_transaction


def tenant_document_database_for(document_database_url: str, document_database_name: str) -> TenantDocumentDatabase:
    """The client connects on its first operation, not here."""
    client: MongoClient = MongoClient(document_database_url, tz_aware=True, uuidRepresentation="standard")
    return TenantDocumentDatabase(client[document_database_name], mongodb_transaction_runner(client))


def get_tenant_document_collections(
    request: Request, tenant: ResolvedTenant = Depends(resolve_request_tenant)
) -> TenantDocumentCollections:
    """The collections of the request's tenant (`create_app` keeps the database in the application state)."""
    return request.app.state.tenant_document_database.collections_for(tenant.tenant_slug)
