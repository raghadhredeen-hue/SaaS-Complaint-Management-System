"""D7: the sentiment intensity is one priority signal; when the provider fails the priority comes from the other signals."""

from uuid import uuid4

from message_broker import (
    ActiveDepartmentSnapshot,
    AiAnalysisSettingsSnapshot,
    ComplaintAnalysisContext,
    ComplaintCreated,
    PriorityLevelSnapshot,
)

from ai_microservice.complaint_analysis_pipeline import ComplaintAnalysisPipeline, build_complaint_analysis_pipeline

HIGH, LOW = (
    PriorityLevelSnapshot(priority_level_id=uuid4(), urgency_rank=1, minimum_urgency_score=0.7),
    PriorityLevelSnapshot(priority_level_id=uuid4(), urgency_rank=2, minimum_urgency_score=0.0,
                          is_fallback_when_assessment_fails=True),
)
BILLING = ActiveDepartmentSnapshot(
    department_id=uuid4(), department_name_ar="الفوترة", department_name_en="Billing", department_description="فاتورة مبلغ دفع",
)
COMPLAINT = ComplaintCreated(
    tenant_id=uuid4(), tenant_slug="north-telecom", complaint_id=uuid4(), complaint_title="الفاتورة 4567891",
    complaint_description="خصموا المبلغ مرتين وأنا غاضب جدا",
    analysis_context=ComplaintAnalysisContext(
        active_departments=(BILLING,),
        ai_analysis_settings=AiAnalysisSettingsSnapshot(classification_confidence_threshold=0.5),
        priority_levels=(HIGH, LOW),
    ),
)


def _pipeline_with(sentiment_estimator) -> ComplaintAnalysisPipeline:
    working = build_complaint_analysis_pipeline()
    return ComplaintAnalysisPipeline(
        working._normalize_text, working._department_classifier_for, working._urgency_score_estimator,
        working._priority_level_selector, working._text_embedder, working._detail_extractor,
        sentiment_intensity_estimator=sentiment_estimator,
    )


class FixedIntensity:
    def __init__(self) -> None:
        self.texts: list[str] = []

    def estimate_sentiment_intensity(self, complaint_text: str) -> float:
        self.texts.append(complaint_text)
        return 0.9


class UnreachableProvider:
    def estimate_sentiment_intensity(self, complaint_text: str) -> float:
        raise TimeoutError("the provider did not answer")


def test_an_intense_complaint_rises_to_a_more_urgent_level_and_the_intensity_is_published() -> None:
    estimator = FixedIntensity()

    result = _pipeline_with(estimator).analyse_complaint(COMPLAINT)

    assert result.sentiment_intensity == 0.9
    assert result.priority_level_id == HIGH.priority_level_id
    assert estimator.texts == ["الفاتورة 4567891\nخصموا المبلغ مرتين وأنا غاضب جدا"]


def test_a_failing_provider_leaves_the_intensity_empty_and_the_priority_from_the_other_signals() -> None:
    without_provider = _pipeline_with(None).analyse_complaint(COMPLAINT)

    result = _pipeline_with(UnreachableProvider()).analyse_complaint(COMPLAINT)

    assert result.sentiment_intensity is None and without_provider.sentiment_intensity is None
    assert result.priority_level_id == without_provider.priority_level_id == LOW.priority_level_id
    assert result.priority_assessment_failed is False
    assert result.suggested_department_id == BILLING.department_id
    assert [detail.detail_text for detail in result.extracted_complaint_details] == ["4567891"]


def test_the_pipeline_built_for_running_has_no_provider_without_a_key(monkeypatch) -> None:
    monkeypatch.delenv("SENTIMENT_PROVIDER_API_KEY", raising=False)

    assert build_complaint_analysis_pipeline()._sentiment_intensity_estimator is None
