"""FR-09 in the shared Document Database: one collection pair per tenant, named with its slug.

Versions in `complaint_form_versions_<slug>` with one published, answers in `complaint_form_answers_<slug>`
keyed by the complaint. Runs on mongomock (tests/database_fixtures/document_database.py).
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pymongo.errors import DuplicateKeyError

from core_service.complaint_lifecycle.complaint_summary import ComplaintFormAnswers
from core_service.dynamic_form_engine.complaint_form_answer_reading import ComplaintFormAnswerReading
from core_service.dynamic_form_engine.complaint_form_publishing import (
    ComplaintFormFieldChanges,
    ComplaintFormPublishing,
)
from core_service.dynamic_form_engine.complaint_form_version import (
    ComplaintFormFieldType,
    ComplaintFormVersion,
    ComplaintFormVersionStatus,
)
from core_service.repositories.dynamic_form_engine.complaint_form_answers_repository import (
    DocumentComplaintFormAnswersRepository,
)
from core_service.repositories.dynamic_form_engine.complaint_form_version_repository import (
    DocumentComplaintFormVersionRepository,
)
from core_service.tests.database_fixtures.document_database import in_memory_document_database

ADMIN = uuid4()


def _changes(label, field_type="text", key=None, is_required=False):
    return ComplaintFormFieldChanges(key, ComplaintFormFieldType(field_type), label, label + " (en)", is_required)


@pytest.fixture
def database():
    return in_memory_document_database()


def _repositories(database, tenant_slug="north-telecom"):
    collections = database.collections_for(tenant_slug)
    locks = []
    versions = DocumentComplaintFormVersionRepository(collections, lock_publishing=lambda: locks.append(tenant_slug))
    return versions, DocumentComplaintFormAnswersRepository(collections), locks


def test_publishing_twice_archives_and_a_complaint_keeps_its_version_and_answers(database) -> None:
    versions, answers, locks = _repositories(database)
    publishing = ComplaintFormPublishing(versions, versions)
    first = publishing.publish_complaint_form([_changes("رقم الحساب", is_required=True), _changes("المبلغ", "number")], ADMIN)
    account_key, amount_key = (field.key for field in first.fields)
    complaint_id = uuid4()
    answers.add_complaint_form_answers(
        complaint_id, ComplaintFormAnswers(first.complaint_form_version_id, {account_key: "77-1234", amount_key: 1500.5})
    )
    second = publishing.publish_complaint_form([_changes("رقم الاشتراك", key=account_key, is_required=True)], ADMIN)

    assert versions.find_published_complaint_form() == second
    assert versions.find_complaint_form_version(first.complaint_form_version_id) == ComplaintFormVersion(
        first.complaint_form_version_id, 1, first.fields, ComplaintFormVersionStatus.ARCHIVED, first.published_at, ADMIN
    )
    stored = database.collections_for("north-telecom").complaint_form_versions.find({}, {"_id": 0, "version_number": 1, "status": 1})
    assert sorted((item["version_number"], item["status"]) for item in stored) == [(1, "archived"), (2, "published")]
    answered = ComplaintFormAnswerReading(answers, versions).answered_fields_of(complaint_id)
    assert [(item.field.label_ar, item.answer) for item in answered] == [("رقم الحساب", "77-1234"), ("المبلغ", 1500.5)]
    assert len(locks) == 2  # every save takes the tenant's publishing lock


def test_the_collection_keeps_one_published_version(database) -> None:
    versions, _answers, _locks = _repositories(database)

    def version(number):
        return ComplaintFormVersion(uuid4(), number, (), ComplaintFormVersionStatus.PUBLISHED, datetime.now(UTC), ADMIN)

    versions.publish_complaint_form_version(version(1), archived_version_id=None)
    with pytest.raises(DuplicateKeyError):
        versions.publish_complaint_form_version(version(2), archived_version_id=None)


def test_archiving_and_publishing_run_in_one_transaction() -> None:
    import mongomock

    from core_service.repositories.dynamic_form_engine.tenant_document_collections import TenantDocumentDatabase

    transactions = []

    def run_in_transaction(work):
        transactions.append("begin")
        work(None)
        transactions.append("commit")

    database = TenantDocumentDatabase(mongomock.MongoClient(tz_aware=True)["forms"], run_in_transaction)
    versions, _answers, _locks = _repositories(database)
    publishing = ComplaintFormPublishing(versions, versions)
    publishing.publish_complaint_form([_changes("الحقل")], ADMIN)
    publishing.publish_complaint_form([_changes("حقل آخر")], ADMIN)

    assert transactions == ["begin", "commit", "begin", "commit"]


def test_each_tenant_has_its_own_collections(database) -> None:
    north_versions, north_answers, _ = _repositories(database, "north-telecom")
    south_versions, south_answers, _ = _repositories(database, "south-bank")
    published = ComplaintFormPublishing(north_versions, north_versions).publish_complaint_form([_changes("الحقل")], ADMIN)
    complaint_id = uuid4()
    north_answers.add_complaint_form_answers(complaint_id, ComplaintFormAnswers(published.complaint_form_version_id, {}))

    assert sorted(database.database.list_collection_names()) == [
        "complaint_form_answers_north-telecom", "complaint_form_answers_south-bank",
        "complaint_form_versions_north-telecom", "complaint_form_versions_south-bank",
    ]
    assert south_versions.find_published_complaint_form() is None
    assert south_answers.find_complaint_form_answers(complaint_id) is None


def test_the_answers_of_several_complaints_are_read_at_once(database) -> None:
    _versions, answers, _locks = _repositories(database)
    version_id, first, second, without = uuid4(), uuid4(), uuid4(), uuid4()
    answers.add_complaint_form_answers(first, ComplaintFormAnswers(version_id, {"field_a": "نص"}))
    answers.add_complaint_form_answers(second, ComplaintFormAnswers(version_id, {"field_a": 7, "field_b": "2026-11-20"}))

    found = answers.find_complaint_form_answers_of([first, second, without])

    assert found == {
        first: ComplaintFormAnswers(version_id, {"field_a": "نص"}),
        second: ComplaintFormAnswers(version_id, {"field_a": 7, "field_b": "2026-11-20"}),
    }
    with pytest.raises(DuplicateKeyError):  # one answers document per complaint
        answers.add_complaint_form_answers(first, ComplaintFormAnswers(version_id, {}))


def test_the_indexes_of_a_tenant_s_collections(database) -> None:
    collections = database.collections_for("north-telecom")

    version_indexes = collections.complaint_form_versions.index_information()
    answer_indexes = collections.complaint_form_answers.index_information()

    assert {name: info.get("unique", False) for name, info in version_indexes.items() if name != "_id_"} == {
        "complaint_form_version_id_1": True, "version_number_1": True, "status_1": True,
    }
    assert version_indexes["status_1"]["partialFilterExpression"] == {"status": "published"}
    assert {name: info.get("unique", False) for name, info in answer_indexes.items() if name != "_id_"} == {
        "complaint_id_1": True, "form_version_id_1": False,
    }
