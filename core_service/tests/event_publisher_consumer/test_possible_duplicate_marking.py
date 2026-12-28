"""A complaint whose text is at least 0.90 similar to an earlier complaint of the same customer is marked as its
possible duplicate when its embedding is stored, for the staff only, with nothing to clear it (the SQL is tested on
PostgreSQL; this checks the rule and that both ways an embedding arrives apply it)."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from message_broker import AIAnalysisCompleted

from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.event_publisher_consumer.ai_analysis_result_application import AiAnalysisResultApplication
from core_service.event_publisher_consumer.complaint_text_embedding import POSSIBLE_DUPLICATE_MINIMUM_SIMILARITY
from core_service.event_publisher_consumer.complaint_text_embedding_storage import ComplaintTextEmbeddingStorage
from core_service.tests.in_memory_repositories.in_memory_complaint_text_embedding_repository import (
    InMemoryComplaintTextEmbeddingRepository,
)
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository

ENCODER = "token-hashing"
NOW = datetime.now(UTC)


def _two_complaints(complaints, same_customer: bool = True):
    customer = uuid4()
    earlier = complaints.add_complaint(reference_number="C-000001", customer_account_id=customer,
                                       submitted_at=NOW - timedelta(hours=1))
    later = complaints.add_complaint(reference_number="C-000002", customer_account_id=customer if same_customer else uuid4(),
                                     submitted_at=NOW)
    return earlier, later


def test_the_threshold_is_the_agreed_one() -> None:
    assert POSSIBLE_DUPLICATE_MINIMUM_SIMILARITY == 0.90


def test_an_embedding_from_an_analysis_result_marks_the_complaint(complaints, priority_assignment) -> None:
    embeddings = InMemoryComplaintTextEmbeddingRepository(complaints)
    earlier, later = _two_complaints(complaints)
    storage = ComplaintTextEmbeddingStorage(embeddings)
    storage.store_complaint_text_embedding(earlier.complaint_id, ENCODER, [1.0, 0.0])
    application = AiAnalysisResultApplication(
        ComplaintDepartmentRouting(complaints, InMemoryDepartmentRepository([]), priority_assignment._domain_event_dispatcher),
        priority_assignment, storage,
    )

    application.apply_ai_analysis_result(AIAnalysisCompleted(
        tenant_id=uuid4(), complaint_id=later.complaint_id, is_unclassified=True,
        priority_level_id=priority_assignment._priority_level_reader.get_fallback_priority_level().priority_level_id,
        priority_assessment_failed=False, complaint_text_embedding=[0.95, 0.3122], complaint_text_embedding_encoder=ENCODER,
    ))

    assert complaints.find_complaint_summary(later.complaint_id).possible_duplicate_of.reference_number == "C-000001"
    assert complaints.find_complaint_summary(earlier.complaint_id).possible_duplicate_of is None


def test_below_the_threshold_or_of_another_customer_nothing_is_marked(complaints) -> None:
    embeddings = InMemoryComplaintTextEmbeddingRepository(complaints)
    storage = ComplaintTextEmbeddingStorage(embeddings)
    earlier, later = _two_complaints(complaints)
    other_earlier, other_later = _two_complaints(complaints, same_customer=False)
    for complaint, values in [(earlier, [1.0, 0.0]), (later, [0.89, 0.456]), (other_earlier, [1.0, 0.0]), (other_later, [1.0, 0.0])]:
        storage.store_complaint_text_embedding(complaint.complaint_id, ENCODER, values)

    assert [complaint.possible_duplicate_of_complaint_id for complaint in (earlier, later, other_earlier, other_later)] == [None] * 4


def test_an_all_zero_embedding_marks_nothing(complaints) -> None:
    embeddings = InMemoryComplaintTextEmbeddingRepository(complaints)
    storage = ComplaintTextEmbeddingStorage(embeddings)
    earlier, later = _two_complaints(complaints)
    storage.store_complaint_text_embedding(earlier.complaint_id, ENCODER, [1.0, 0.0])

    storage.store_complaint_text_embedding(later.complaint_id, ENCODER, [0.0, 0.0])

    assert later.possible_duplicate_of_complaint_id is None
