"""FR-35 on PostgreSQL: pgvector in the tenant's database, the stored embedding, and the nearest complaints in SQL
(same encoder only, within the visibility, nearest first).

Runs on tenant databases provisioned for the test session (TEST_POSTGRESQL_ADMIN_URL); skipped without it.

Sprint 4 (automatic analysis): the employee's assignment is written by SQL in the visibility test; assigning
returns with the complaint handling (Sprint 5).
"""

import pytest

pytestmark = pytest.mark.requires_tenant_database


def _complaint(session, title="عنوان"):
    from uuid import uuid4

    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.complaint_lifecycle.complaint_summary import NewComplaint
    from core_service.authentication.account_type import AccountType
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    customer = add_test_account(session, AccountType.CUSTOMER)
    complaints = SqlAlchemyComplaintRecordRepository(session)
    complaint_id = uuid4()
    complaints.add_new_complaint(NewComplaint(
        complaint_id, complaints.allocate_reference_number(), customer.user_account_id, title, "وصف"
    ))
    return complaint_id


def test_the_vector_extension_is_in_the_tenant_database(tenant_database_session) -> None:
    from sqlalchemy import text

    assert tenant_database_session.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector'")).scalar_one() == "vector"


def test_embeddings_are_stored_replaced_and_searched_nearest_first(tenant_database_session) -> None:
    from core_service.repositories.event_publisher_consumer.complaint_text_embedding_tables import SqlAlchemyComplaintTextEmbeddingRepository
    from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityScope

    session = tenant_database_session
    repository = SqlAlchemyComplaintTextEmbeddingRepository(session)
    billing, near, nearer, far, other_encoder, without = (_complaint(session, title) for title in (
        "خصم مكرر", "قريب", "أقرب", "بعيد", "مشفّر آخر", "بلا تمثيل",
    ))
    for complaint_id, values, encoder in [
        (billing, [1, 0, 0], "token-hashing"), (near, [0.6, 0.8, 0], "token-hashing"), (nearer, [0.8, 0.6, 0], "token-hashing"),
        (far, [0, 0, 1], "token-hashing"), (other_encoder, [1, 0], "arabert:model"),
    ]:
        repository.store_complaint_text_embedding(complaint_id, encoder, values)
    repository.store_complaint_text_embedding(near, "token-hashing", [0.7, 0.71414, 0])  # replaced, not added

    found = repository.find_similar_complaints(billing, ComplaintVisibilityScope(), 3)

    assert [item.complaint_id for item in found] == [nearer, near, far]
    assert [round(item.similarity, 2) for item in found] == [0.8, 0.7, 0.0]
    assert repository.has_complaint_text_embedding(billing) and not repository.has_complaint_text_embedding(without)
    assert without in [item.complaint_id for item in repository.list_complaints_without_text_embedding()]


def test_the_search_keeps_the_account_s_visibility(tenant_database_session) -> None:
    from core_service.repositories.event_publisher_consumer.complaint_text_embedding_tables import SqlAlchemyComplaintTextEmbeddingRepository
    from sqlalchemy import text
    from core_service.authentication.account_type import AccountType
    from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityScope
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    session = tenant_database_session
    employee = add_test_account(session, AccountType.TENANT_EMPLOYEE)
    repository = SqlAlchemyComplaintTextEmbeddingRepository(session)
    own, assigned, not_assigned = (_complaint(session) for _ in range(3))
    for complaint_id in (own, assigned):
        session.execute(text("UPDATE complaints SET assigned_employee_account_id = :employee WHERE complaint_id = :id"),
                        {"employee": employee.user_account_id, "id": complaint_id})  # the assignment itself: Sprint 5
    for complaint_id, values in [(own, [1, 0]), (assigned, [0.6, 0.8]), (not_assigned, [0.99, 0.14])]:
        repository.store_complaint_text_embedding(complaint_id, "token-hashing", values)

    found = repository.find_similar_complaints(
        own, ComplaintVisibilityScope(assigned_employee_account_id=employee.user_account_id), 3
    )

    assert [item.complaint_id for item in found] == [assigned]
