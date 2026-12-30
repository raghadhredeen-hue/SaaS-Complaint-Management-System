"""A Document Database for tests: mongomock, an in-memory stand-in for MongoDB.

mongomock has no sessions, so the test transaction runner runs the work without one:
the transaction itself is checked on a real MongoDB (replica set), not here.
"""

import mongomock

from core_service.repositories.dynamic_form_engine.tenant_document_collections import TenantDocumentDatabase


def in_memory_document_database() -> TenantDocumentDatabase:
    client = mongomock.MongoClient(tz_aware=True)
    return TenantDocumentDatabase(client["complaint_forms_test"], run_in_transaction=lambda work: work(None))
