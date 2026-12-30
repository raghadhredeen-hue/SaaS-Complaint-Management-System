"""One `ComplaintCreated` in, one `AIAnalysisCompleted` out, decided only from the tenant's own snapshot."""

from uuid import uuid4

from message_broker import (
    ActiveDepartmentSnapshot,
    AiAnalysisSettingsSnapshot,
    ComplaintAnalysisContext,
    ComplaintCreated,
    PriorityLevelSnapshot,
)

from ai_microservice.complaint_analysis_pipeline import build_complaint_analysis_pipeline

HIGH, MEDIUM, LOW = (
    PriorityLevelSnapshot(priority_level_id=uuid4(), urgency_rank=1, minimum_urgency_score=0.7),
    PriorityLevelSnapshot(priority_level_id=uuid4(), urgency_rank=2, minimum_urgency_score=0.4,
                          is_fallback_when_assessment_fails=True),
    PriorityLevelSnapshot(priority_level_id=uuid4(), urgency_rank=3, minimum_urgency_score=0.0),
)
BILLING = ActiveDepartmentSnapshot(
    department_id=uuid4(), department_name_ar="الفوترة", department_name_en="Billing",
    department_description="فاتورة مبلغ دفع",
)


def _complaint(text: str, levels=(HIGH, MEDIUM, LOW), threshold: float = 0.6) -> ComplaintCreated:
    return ComplaintCreated(
        tenant_id=uuid4(), tenant_slug="north-telecom", complaint_id=uuid4(), complaint_title="شكوى",
        complaint_description=text,
        analysis_context=ComplaintAnalysisContext(
            active_departments=(BILLING,),
            ai_analysis_settings=AiAnalysisSettingsSnapshot(classification_confidence_threshold=threshold),
            priority_levels=levels,
        ),
    )


def test_result_names_the_tenant_department_and_one_of_its_priority_levels() -> None:
    complaint = _complaint("خصموا مبلغ الفاتورة مرتين وهذا عاجل جدا")

    result = build_complaint_analysis_pipeline().analyse_complaint(complaint)

    assert (result.tenant_id, result.complaint_id) == (complaint.tenant_id, complaint.complaint_id)
    assert result.suggested_department_id == BILLING.department_id
    assert result.priority_level_id in {HIGH.priority_level_id, MEDIUM.priority_level_id, LOW.priority_level_id}
    assert result.priority_assessment_failed is False


def test_a_tenant_trigger_keyword_forces_its_level_whatever_the_score() -> None:
    critical = PriorityLevelSnapshot(
        priority_level_id=uuid4(), urgency_rank=1, minimum_urgency_score=0.9, trigger_keywords=("قطع الخدمة",)
    )
    complaint = _complaint("هددوني بقطع الخدمة عن المنزل", levels=(critical, HIGH, MEDIUM, LOW))

    assert build_complaint_analysis_pipeline().analyse_complaint(complaint).priority_level_id == critical.priority_level_id


def test_calm_complaint_gets_the_least_urgent_level_of_the_tenant() -> None:
    result = build_complaint_analysis_pipeline().analyse_complaint(_complaint("أرغب في نسخة من الفاتورة"))

    assert result.priority_level_id == LOW.priority_level_id


def test_the_type_the_customer_chose_sets_the_level_of_a_calm_complaint() -> None:
    """D17: the snapshot carries the type's level; it comes before the urgency score."""
    complaint = _complaint("أرغب في نسخة من الفاتورة")
    with_type = complaint.model_copy(update={"analysis_context": complaint.analysis_context.model_copy(
        update={"complaint_type_priority_level_id": HIGH.priority_level_id})})

    result = build_complaint_analysis_pipeline().analyse_complaint(with_type)

    assert (result.priority_level_id, result.priority_assessment_failed) == (HIGH.priority_level_id, False)


def test_the_same_text_follows_each_tenant_s_own_configuration() -> None:
    """Nothing in the analysis is fixed: two tenants with different departments and levels get different answers."""
    utilities = ActiveDepartmentSnapshot(
        department_id=uuid4(), department_name_ar="العدادات", department_name_en="Meters",
        department_description="عداد كهرباء قراءة",
    )
    critical = PriorityLevelSnapshot(
        priority_level_id=uuid4(), urgency_rank=1, minimum_urgency_score=0.9, trigger_keywords=("عداد",),
    )
    text = "قراءة العداد في الفاتورة خاطئة والمبلغ كبير"  # two Billing words, two Meters words
    north = _complaint(text)
    south = north.model_copy(update={"analysis_context": ComplaintAnalysisContext(
        active_departments=(utilities,),
        ai_analysis_settings=AiAnalysisSettingsSnapshot(classification_confidence_threshold=0.5),
        priority_levels=(critical, MEDIUM, LOW),
    )})
    pipeline = build_complaint_analysis_pipeline()

    north_result, south_result = pipeline.analyse_complaint(north), pipeline.analyse_complaint(south)

    assert north_result.suggested_department_id == BILLING.department_id
    assert south_result.suggested_department_id == utilities.department_id
    assert south_result.priority_level_id == critical.priority_level_id
    assert north_result.priority_level_id in {level.priority_level_id for level in (HIGH, MEDIUM, LOW)}


def test_the_result_carries_the_text_embedding_of_unit_length_and_its_encoder() -> None:
    """FR-35: the embedding of the normalized title and description, from the encoder named by the configuration."""
    import math

    result = build_complaint_analysis_pipeline().analyse_complaint(_complaint("خصموا مبلغ الفاتورة مرتين"))

    assert result.complaint_text_embedding_encoder == "token-hashing"
    assert len(result.complaint_text_embedding) == 1024
    assert math.isclose(math.sqrt(sum(value * value for value in result.complaint_text_embedding)), 1.0, rel_tol=1e-6)


def test_texts_that_share_words_are_closer_than_texts_that_do_not() -> None:
    pipeline = build_complaint_analysis_pipeline()

    def embedding(text):
        return pipeline.analyse_complaint(_complaint(text)).complaint_text_embedding

    def cosine(a, b):
        return sum(x * y for x, y in zip(a, b))

    billing, billing_again, internet = (
        embedding("خصموا مبلغ الفاتورة مرتين"), embedding("الفاتورة خصمت المبلغ مرتين"), embedding("انقطاع الانترنت في المنزل"),
    )
    assert cosine(billing, billing_again) > cosine(billing, internet)


def test_a_failing_embedding_never_costs_the_complaint_its_analysis() -> None:
    from ai_microservice.complaint_analysis_pipeline import ComplaintAnalysisPipeline
    from ai_microservice.similarity_embedding.complaint_text_embedding import ComplaintTextEmbedder

    class BrokenEncoder:
        encoder_name = "arabert:unreachable"

        def encode(self, normalized_texts):
            raise RuntimeError("the model cannot be loaded")

    working = build_complaint_analysis_pipeline()
    broken = ComplaintAnalysisPipeline(
        working._normalize_text, working._department_classifier_for, working._urgency_score_estimator,
        working._priority_level_selector, ComplaintTextEmbedder(BrokenEncoder()),
    )

    result = broken.analyse_complaint(_complaint("خصموا مبلغ الفاتورة مرتين"))

    assert result.suggested_department_id == BILLING.department_id
    assert (result.complaint_text_embedding, result.complaint_text_embedding_encoder) == (None, None)


def test_an_embedding_requested_for_an_older_complaint_is_the_same_as_at_analysis() -> None:
    from message_broker import ComplaintTextEmbeddingRequested

    from ai_microservice.similarity_embedding.complaint_text_embedding import complaint_text_embedder_from_environment, embedding_computed_for
    from ai_microservice.text_preprocessing.arabic_text_normalizer import normalize_arabic_text

    complaint = _complaint("خصموا مبلغ الفاتورة مرتين")
    requested = ComplaintTextEmbeddingRequested(
        tenant_id=complaint.tenant_id, complaint_id=complaint.complaint_id,
        complaint_title=complaint.complaint_title, complaint_description=complaint.complaint_description,
    )

    computed = embedding_computed_for(requested, complaint_text_embedder_from_environment(), normalize_arabic_text)

    assert (computed.tenant_id, computed.complaint_id, computed.embedding_encoder_name) == (
        complaint.tenant_id, complaint.complaint_id, "token-hashing",
    )
    assert computed.complaint_text_embedding == build_complaint_analysis_pipeline().analyse_complaint(complaint).complaint_text_embedding


def test_the_result_carries_the_details_extracted_from_the_text_as_written() -> None:
    """FR-40: read before normalization, which would remove the / and the $."""
    complaint = _complaint("خصموا 150000 ليرة من الحساب ١٢٣٤٥٦ يوم 2026/12/09").model_copy(
        update={"complaint_title": "الطلب 4567891"}
    )

    result = build_complaint_analysis_pipeline().analyse_complaint(complaint)

    assert [(detail.detail_kind, detail.detail_text) for detail in result.extracted_complaint_details] == [
        ("number", "4567891"), ("amount", "150000 ليرة"), ("number", "١٢٣٤٥٦"), ("date", "2026/12/09"),
    ]


def test_a_text_without_details_gives_an_empty_list_not_none() -> None:
    result = build_complaint_analysis_pipeline().analyse_complaint(_complaint("الخدمة منقطعة منذ يومين"))

    assert result.extracted_complaint_details == []


def test_a_failing_extraction_never_costs_the_complaint_its_analysis() -> None:
    from ai_microservice.complaint_analysis_pipeline import ComplaintAnalysisPipeline

    def broken_extraction(complaint_title, complaint_description):
        raise RuntimeError("a rule broke")

    working = build_complaint_analysis_pipeline()
    broken = ComplaintAnalysisPipeline(
        working._normalize_text, working._department_classifier_for, working._urgency_score_estimator,
        working._priority_level_selector, working._text_embedder, detail_extractor=broken_extraction,
    )

    result = broken.analyse_complaint(_complaint("خصموا مبلغ الفاتورة مرتين"))

    assert result.suggested_department_id == BILLING.department_id
    assert result.complaint_text_embedding is not None
    assert result.extracted_complaint_details is None
