"""FR-40 and duplicate marking on PostgreSQL: the extracted details kept in `complaints` (JSONB), and the
possible duplicate found in SQL among the same customer's earlier complaints (pgvector, same encoder).

Runs on tenant databases provisioned for the test session (TEST_POSTGRESQL_ADMIN_URL); skipped without it.
"""

from datetime import UTC, datetime, timedelta

import pytest

pytestmark = pytest.mark.requires_tenant_database


def _customer(session):
    from core_service.authentication.account_type import AccountType
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    return add_test_account(session, AccountType.CUSTOMER).user_account_id


def _complaint(session, customer_id, minutes_ago: int = 0):
    from uuid import uuid4

    from sqlalchemy import update

    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.complaint_lifecycle.complaint_summary import NewComplaint
    from core_service.repositories.complaint_lifecycle.complaint_tables import ComplaintRow

    complaints = SqlAlchemyComplaintRecordRepository(session)
    complaint_id = uuid4()
    complaints.add_new_complaint(NewComplaint(complaint_id, complaints.allocate_reference_number(), customer_id, "عنوان", "وصف"))
    session.execute(update(ComplaintRow).where(ComplaintRow.complaint_id == complaint_id).values(
        submitted_at=datetime.now(UTC) - timedelta(minutes=minutes_ago)
    ))
    return complaint_id


def test_the_extracted_details_are_kept_replaced_and_listed(tenant_database_session) -> None:
    from core_service.complaint_lifecycle.complaint_listing_criteria import ComplaintListingCriteria
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.complaint_lifecycle.complaint_summary import ComplaintExtractedDetail
    from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityScope

    session = tenant_database_session
    repository = SqlAlchemyComplaintRecordRepository(session)
    with_details, found_nothing, not_analysed = (_complaint(session, _customer(session)) for _ in range(3))
    details = (ComplaintExtractedDetail("number", "4567891"), ComplaintExtractedDetail("amount", "150000 ليرة"))
    repository.record_extracted_complaint_details(with_details, (ComplaintExtractedDetail("date", "1/1/2026"),))
    repository.record_extracted_complaint_details(with_details, details)  # replaced, not added
    repository.record_extracted_complaint_details(found_nothing, ())
    session.flush()
    session.expire_all()

    assert repository.find_complaint_summary(with_details).extracted_complaint_details == details
    assert repository.find_complaint_summary(found_nothing).extracted_complaint_details == ()
    assert repository.find_complaint_summary(not_analysed).extracted_complaint_details is None
    listed = {
        summary.complaint_id: summary.extracted_complaint_details
        for summary in repository.list_complaint_summaries(ComplaintVisibilityScope(), ComplaintListingCriteria()).complaints
    }
    assert listed[with_details] == details


ENCODER = "token-hashing"


def _store(session, complaint_id, values, encoder=ENCODER) -> None:
    from core_service.event_publisher_consumer.complaint_text_embedding_storage import ComplaintTextEmbeddingStorage
    from core_service.repositories.event_publisher_consumer.complaint_text_embedding_tables import SqlAlchemyComplaintTextEmbeddingRepository

    ComplaintTextEmbeddingStorage(SqlAlchemyComplaintTextEmbeddingRepository(session)).store_complaint_text_embedding(
        complaint_id, encoder, values
    )
    session.flush()
    session.expire_all()


def _duplicate_of(session, complaint_id):
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository

    mark = SqlAlchemyComplaintRecordRepository(session).find_complaint_summary(complaint_id).possible_duplicate_of
    return mark.complaint_id if mark else None


def test_a_complaint_like_an_earlier_one_of_its_customer_is_marked_with_the_most_similar(tenant_database_session) -> None:
    session = tenant_database_session
    customer = _customer(session)
    fairly_similar, most_similar, unlike = (_complaint(session, customer, minutes_ago) for minutes_ago in (30, 20, 10))
    new = _complaint(session, customer)
    # each of the earlier two is near the new one, but they are not near each other (0.89)
    for complaint_id, values in [(fairly_similar, [0.92, 0.3919, 0]), (most_similar, [0.97, 0, 0.2431]), (unlike, [0, 1, 0])]:
        _store(session, complaint_id, values)

    _store(session, new, [1, 0, 0])

    assert _duplicate_of(session, new) == most_similar
    assert [_duplicate_of(session, earlier) for earlier in (fairly_similar, most_similar, unlike)] == [None, None, None]


def test_below_the_threshold_another_customer_or_another_encoder_is_no_duplicate(tenant_database_session) -> None:
    session = tenant_database_session
    customer, other_customer = _customer(session), _customer(session)
    below = _complaint(session, customer, 30)
    of_another_customer = _complaint(session, other_customer, 20)
    of_another_encoder = _complaint(session, customer, 10)
    new = _complaint(session, customer)
    _store(session, below, [0.89, 0.456])
    _store(session, of_another_customer, [1, 0])
    _store(session, of_another_encoder, [1, 0], encoder="arabert:model")

    _store(session, new, [1, 0])

    assert _duplicate_of(session, new) is None


def test_an_earlier_complaint_whose_embedding_arrives_late_still_marks_the_later_one(tenant_database_session) -> None:
    session = tenant_database_session
    customer = _customer(session)
    earlier, later = _complaint(session, customer, 30), _complaint(session, customer)
    _store(session, later, [1, 0])  # analysed first: nothing earlier to compare with yet
    assert _duplicate_of(session, later) is None

    _store(session, earlier, [0.95, 0.3122])

    assert (_duplicate_of(session, later), _duplicate_of(session, earlier)) == (earlier, None)


def test_the_listing_names_the_original_by_its_reference_number(tenant_database_session) -> None:
    from core_service.complaint_lifecycle.complaint_listing_criteria import ComplaintListingCriteria
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityScope

    session = tenant_database_session
    customer = _customer(session)
    original, new = _complaint(session, customer, 10), _complaint(session, customer)
    _store(session, original, [1, 0])
    _store(session, new, [1, 0])
    repository = SqlAlchemyComplaintRecordRepository(session)

    listed = {
        summary.complaint_id: summary
        for summary in repository.list_complaint_summaries(ComplaintVisibilityScope(), ComplaintListingCriteria()).complaints
    }

    assert listed[new].possible_duplicate_of.complaint_id == original
    assert listed[new].possible_duplicate_of.reference_number == listed[original].reference_number
