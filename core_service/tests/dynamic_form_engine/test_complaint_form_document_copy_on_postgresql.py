"""Migration 0024 keeps the data: a tenant's form versions and answers are copied from PostgreSQL to the
Document Database before the migration drops them, and the copy can run again without duplicates.

Runs on a tenant database created for this test (TEST_POSTGRESQL_ADMIN_URL); skipped without it.
"""

from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database


def _definition(*labels):
    import json

    return json.dumps({"fields": [
        {"key": f"field_{index}", "field_type": "text", "label_ar": label, "label_en": label, "is_required": False}
        for index, label in enumerate(labels)
    ]})


def test_the_forms_of_a_tenant_database_move_to_the_document_database(postgresql_test_cluster) -> None:
    from sqlalchemy import create_engine, inspect, text
    from sqlalchemy.orm import Session

    import core_service.application_factory  # noqa: F401  (maps every tenant table, as the application does)

    from core_service.repositories.dynamic_form_engine.complaint_form_answers_repository import DocumentComplaintFormAnswersRepository
    from core_service.dynamic_form_engine.complaint_form_document_copy import copy_complaint_forms_to_document_database
    from core_service.dynamic_form_engine.complaint_form_version import ComplaintFormVersionStatus
    from core_service.repositories.dynamic_form_engine.complaint_form_version_repository import DocumentComplaintFormVersionRepository
    from core_service.authentication.account_type import AccountType
    from core_service.tenant_setup.tenant_schema_migration_runner import upgrade_tenant_database
    from core_service.tests.database_fixtures.document_database import in_memory_document_database
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    database_url = postgresql_test_cluster.create_database(f"test_form_copy_{uuid4().hex[:10]}")
    upgrade_tenant_database(database_url, revision="0023")
    engine = create_engine(database_url)
    old_version, published_version, complaint_id = uuid4(), uuid4(), uuid4()
    with Session(engine) as session:
        admin = add_test_account(session, AccountType.TENANT_ADMIN).user_account_id
        customer = add_test_account(session, AccountType.CUSTOMER).user_account_id
        insert_version = text(
            "INSERT INTO complaint_form_versions (complaint_form_version_id, version_number, status, definition, "
            "published_by_account_id) VALUES (:id, :number, :status, CAST(:definition AS jsonb), :admin)"
        )
        session.execute(insert_version, {"id": old_version, "number": 1, "status": "archived",
                                         "definition": _definition("رقم الحساب"), "admin": admin})
        session.execute(insert_version, {"id": published_version, "number": 2, "status": "published",
                                         "definition": _definition("رقم الاشتراك", "المبلغ"), "admin": admin})
        session.execute(text(
            "INSERT INTO complaints (complaint_id, reference_number, customer_account_id, complaint_title, "
            "complaint_description, status, department_routing_state, priority_assignment_state, form_version_id, "
            "form_answers) VALUES (:id, 'C-900001', :customer, 'عنوان', 'وصف', 'new', 'awaiting_analysis', "
            "'awaiting_analysis', :version, CAST(:answers AS jsonb))"
        ), {"id": complaint_id, "customer": customer, "version": old_version, "answers": '{"field_0": "77-1234"}'})
        session.commit()
    database = in_memory_document_database()
    collections = database.collections_for("north-telecom")

    first = copy_complaint_forms_to_document_database(engine, collections)
    again = copy_complaint_forms_to_document_database(engine, collections)  # a rerun after a failure elsewhere
    upgrade_tenant_database(database_url)
    after_migration = copy_complaint_forms_to_document_database(engine, collections)

    assert (first, again, after_migration) == ((2, 1), (2, 1), (0, 0))
    assert collections.complaint_form_versions.count_documents({}) == 2
    assert collections.complaint_form_answers.count_documents({}) == 1
    versions = DocumentComplaintFormVersionRepository(collections, lock_publishing=lambda: None)
    published = versions.find_published_complaint_form()
    assert (published.complaint_form_version_id, published.version_number, [f.label_ar for f in published.fields]) == (
        published_version, 2, ["رقم الاشتراك", "المبلغ"]
    )
    assert versions.find_complaint_form_version(old_version).status is ComplaintFormVersionStatus.ARCHIVED
    answers = DocumentComplaintFormAnswersRepository(collections).find_complaint_form_answers(complaint_id)
    assert (answers.form_version_id, answers.form_answers) == (old_version, {"field_0": "77-1234"})
    schema = inspect(engine)
    assert not schema.has_table("complaint_form_versions")
    assert {"form_version_id", "form_answers"}.isdisjoint(column["name"] for column in schema.get_columns("complaints"))
    engine.dispose()
