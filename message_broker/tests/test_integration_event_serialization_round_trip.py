from uuid import uuid4

import pytest
from pydantic import ValidationError

from message_broker import (
    AIAnalysisCompleted,
    ActiveDepartmentSnapshot,
    AiAnalysisSettingsSnapshot,
    ComplaintAnalysisContext,
    ComplaintCreated,
    ExtractedComplaintDetail,
    PriorityLevelSnapshot,
)


def _priority_levels() -> tuple[PriorityLevelSnapshot, ...]:
    return (
        PriorityLevelSnapshot(
            priority_level_id=uuid4(), urgency_rank=1, minimum_urgency_score=0.7,
            trigger_keywords=("حريق", "تسرب غاز"),
        ),
        PriorityLevelSnapshot(
            priority_level_id=uuid4(), urgency_rank=2, minimum_urgency_score=0.4,
            is_fallback_when_assessment_fails=True,
        ),
        PriorityLevelSnapshot(priority_level_id=uuid4(), urgency_rank=3, minimum_urgency_score=0.0),
    )


def _complaint_created() -> ComplaintCreated:
    return ComplaintCreated(
        tenant_id=uuid4(),
        tenant_slug="any-tenant",
        complaint_id=uuid4(),
        complaint_title="انقطاع الخدمة",
        complaint_description="الخدمة منقطعة منذ يومين",
        analysis_context=ComplaintAnalysisContext(
            active_departments=(ActiveDepartmentSnapshot(
                department_id=uuid4(), department_name_ar="الدعم الفني", department_name_en="Technical support"
            ),),
            ai_analysis_settings=AiAnalysisSettingsSnapshot(classification_confidence_threshold=0.6),
            priority_levels=_priority_levels(),
        ),
    )


def test_complaint_created_survives_json_round_trip_with_tenant_priority_levels() -> None:
    event = _complaint_created()

    restored = ComplaintCreated.model_validate_json(event.model_dump_json())

    assert restored == event
    assert restored.schema_version == 1
    assert [level.urgency_rank for level in restored.analysis_context.priority_levels] == [1, 2, 3]


def test_ai_analysis_completed_survives_json_round_trip() -> None:
    event = AIAnalysisCompleted(
        tenant_id=uuid4(), complaint_id=uuid4(), suggested_department_id=uuid4(),
        classification_confidence=0.82, is_unclassified=False,
        priority_level_id=uuid4(), priority_assessment_failed=False, sentiment_intensity=None,
    )

    assert AIAnalysisCompleted.model_validate_json(event.model_dump_json()) == event


def test_analysis_context_requires_at_least_one_priority_level() -> None:
    with pytest.raises(ValidationError):
        ComplaintAnalysisContext(
            active_departments=(),
            ai_analysis_settings=AiAnalysisSettingsSnapshot(classification_confidence_threshold=0.6),
            priority_levels=(),
        )


def test_minimum_urgency_score_outside_zero_to_one_is_rejected() -> None:
    with pytest.raises(ValidationError):
        PriorityLevelSnapshot(priority_level_id=uuid4(), urgency_rank=1, minimum_urgency_score=1.5)


def test_consumer_ignores_fields_added_by_a_newer_producer() -> None:
    payload = _complaint_created().model_dump(mode="json")
    payload["field_added_in_a_later_version"] = "ignored"

    assert ComplaintCreated.model_validate(payload).complaint_title == "انقطاع الخدمة"


def test_the_events_travel_on_two_queues_with_one_dead_letter_queue() -> None:
    """The architecture: a ComplaintCreated queue, an AIAnalysisCompleted queue, and one dead-letter queue.

    The embedding request rides the ComplaintCreated queue (towards the AI Microservice) and the
    computed embedding rides the AIAnalysisCompleted queue (towards Core Service).
    """
    from message_broker import (
        AIAnalysisCompleted,
        ComplaintCreated,
        ComplaintTextEmbeddingComputed,
        ComplaintTextEmbeddingRequested,
        dead_letter_queue_name_for,
        queue_name_for,
    )

    assert queue_name_for(ComplaintCreated) == queue_name_for(ComplaintTextEmbeddingRequested) == "complaint_created"
    assert queue_name_for(AIAnalysisCompleted) == queue_name_for(ComplaintTextEmbeddingComputed) == "ai_analysis_completed"
    assert {
        dead_letter_queue_name_for(event_type)
        for event_type in (ComplaintCreated, AIAnalysisCompleted, ComplaintTextEmbeddingRequested, ComplaintTextEmbeddingComputed)
    } == {"dead_letter"}


def test_a_queue_names_its_events_and_the_one_a_message_without_a_name_is() -> None:
    """The message carries its event name; a message published before names were sent is the queue's own event."""
    from message_broker import (
        AIAnalysisCompleted,
        ComplaintCreated,
        ComplaintTextEmbeddingComputed,
        ComplaintTextEmbeddingRequested,
        event_type_named,
    )

    assert event_type_named("complaint_created", "ComplaintTextEmbeddingRequested") is ComplaintTextEmbeddingRequested
    assert event_type_named("ai_analysis_completed", "ComplaintTextEmbeddingComputed") is ComplaintTextEmbeddingComputed
    assert event_type_named("complaint_created", None) is ComplaintCreated
    assert event_type_named("ai_analysis_completed", None) is AIAnalysisCompleted
    assert event_type_named("complaint_created", "AIAnalysisCompleted") is None
    assert event_type_named("ai_analysis_completed", "SomethingElse") is None


def test_an_analysis_result_carries_its_embedding_and_an_older_one_still_reads() -> None:
    """FR-35: the embedding is an optional field (ADR-014), so a result without it stays valid."""
    with_embedding = AIAnalysisCompleted(
        tenant_id=uuid4(), complaint_id=uuid4(), is_unclassified=True, priority_level_id=uuid4(),
        priority_assessment_failed=False, complaint_text_embedding=[0.6, 0.8], complaint_text_embedding_encoder="token-hashing",
    )
    older = with_embedding.model_dump(mode="json")
    del older["complaint_text_embedding"], older["complaint_text_embedding_encoder"]

    assert AIAnalysisCompleted.model_validate_json(with_embedding.model_dump_json()) == with_embedding
    assert AIAnalysisCompleted.model_validate(older).complaint_text_embedding is None


def test_an_embedding_computed_on_request_survives_json_round_trip_and_is_never_empty() -> None:
    from message_broker import ComplaintTextEmbeddingComputed, ComplaintTextEmbeddingRequested

    requested = ComplaintTextEmbeddingRequested(
        tenant_id=uuid4(), complaint_id=uuid4(), complaint_title="انقطاع", complaint_description="انقطاع الخدمة"
    )
    computed = ComplaintTextEmbeddingComputed(
        tenant_id=requested.tenant_id, complaint_id=requested.complaint_id, complaint_text_embedding=[1.0, 0.0],
        embedding_encoder_name="token-hashing",
    )

    assert ComplaintTextEmbeddingRequested.model_validate_json(requested.model_dump_json()) == requested
    assert ComplaintTextEmbeddingComputed.model_validate_json(computed.model_dump_json()) == computed
    with pytest.raises(ValidationError):
        ComplaintTextEmbeddingComputed(
            tenant_id=uuid4(), complaint_id=uuid4(), complaint_text_embedding=[], embedding_encoder_name="token-hashing"
        )


def test_ai_analysis_completed_carries_extracted_complaint_details_through_json() -> None:
    event = AIAnalysisCompleted(
        tenant_id=uuid4(), complaint_id=uuid4(), is_unclassified=True,
        priority_level_id=uuid4(), priority_assessment_failed=False,
        extracted_complaint_details=[
            ExtractedComplaintDetail(detail_kind="date", detail_text="2026/12/09"),
            ExtractedComplaintDetail(detail_kind="amount", detail_text="150000 ليرة"),
            ExtractedComplaintDetail(detail_kind="number", detail_text="٤٥٦٧٨٩"),
        ],
    )

    restored = AIAnalysisCompleted.model_validate_json(event.model_dump_json())

    assert restored == event
    assert [detail.detail_kind for detail in restored.extracted_complaint_details] == ["date", "amount", "number"]


def test_ai_analysis_completed_without_extracted_details_stays_valid() -> None:
    older_message = AIAnalysisCompleted(
        tenant_id=uuid4(), complaint_id=uuid4(), is_unclassified=True,
        priority_level_id=uuid4(), priority_assessment_failed=False,
    ).model_dump_json(exclude={"extracted_complaint_details"})

    assert AIAnalysisCompleted.model_validate_json(older_message).extracted_complaint_details is None


def test_extracted_detail_of_an_unknown_kind_is_rejected() -> None:
    with pytest.raises(ValidationError):
        ExtractedComplaintDetail(detail_kind="product", detail_text="هاتف")


def test_complaint_created_carries_the_level_of_the_chosen_complaint_type_through_json() -> None:
    """D17: the customer's complaint type travels as its priority level; without a type it is None."""
    levels = _priority_levels()
    created = _complaint_created()
    with_type = created.model_copy(update={"analysis_context": created.analysis_context.model_copy(
        update={"priority_levels": levels, "complaint_type_priority_level_id": levels[2].priority_level_id})})

    restored = ComplaintCreated.model_validate_json(with_type.model_dump_json())

    assert restored.analysis_context.complaint_type_priority_level_id == levels[2].priority_level_id
    assert ComplaintCreated.model_validate_json(created.model_dump_json()).analysis_context.complaint_type_priority_level_id is None
