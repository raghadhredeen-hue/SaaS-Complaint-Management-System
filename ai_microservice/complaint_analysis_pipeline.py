"""`ComplaintAnalysisPipeline`: one `ComplaintCreated` in, one `AIAnalysisCompleted` out (ADR-008).

Order: preprocessing → pattern extraction → classification → sentiment → urgency → priority →
text embedding. Every step uses only what the event carries (the tenant's departments, threshold
and priority levels), never a database. The department classifier is the tenant's own layer
when it has one, otherwise the description similarity (`TenantClassifierSelection`).
Pattern extraction (FR-40) reads the title and description as written (it needs the `/` and
`$` that normalization removes). Sentiment (D7) sends the same text, masked by the same rules,
to the external provider; its intensity is one more urgency signal. Pattern extraction,
sentiment and the text embedding (FR-35) are the optional steps: if one fails, the result is
published without it, so none ever costs a complaint its department and priority.
"""

import logging
from collections.abc import Callable

from message_broker import (
    ActiveDepartmentSnapshot,
    AIAnalysisCompleted,
    ComplaintCreated,
    ExtractedComplaintDetail,
)

from ai_microservice.classification.confidence_threshold_decision import decide_department
from ai_microservice.classification.department_classifier_protocol import DepartmentClassifier
from ai_microservice.classification.department_description_similarity_classifier import (
    DepartmentDescriptionSimilarityClassifier,
)
from ai_microservice.classification.tenant_classifier_layer_cache import (
    TenantClassifierLayerCache,
    registry_path_from_environment,
)
from ai_microservice.classification.tenant_classifier_selection import TenantClassifierSelection
from ai_microservice.pattern_extraction.complaint_detail_extraction import extract_complaint_details
from ai_microservice.priority_assessment.complaint_type_priority_rule import ComplaintTypePriorityRule
from ai_microservice.priority_assessment.priority_level_selection import PriorityLevelSelector
from ai_microservice.priority_assessment.priority_level_selection_rule_protocol import PriorityAssessmentInput
from ai_microservice.priority_assessment.trigger_keyword_priority_rule import TriggerKeywordPriorityRule
from ai_microservice.priority_assessment.urgency_indicator_extraction import UrgencyScoreEstimator
from ai_microservice.priority_assessment.urgency_score_threshold_priority_rule import (
    UrgencyScoreThresholdPriorityRule,
)
from ai_microservice.sentiment_analysis.external_provider_sentiment_client import (
    sentiment_intensity_estimator_from_environment,
)
from ai_microservice.sentiment_analysis.sentiment_intensity_estimator_protocol import SentimentIntensityEstimator
from ai_microservice.similarity_embedding.complaint_text_embedding import (
    ComplaintTextEmbedder,
    ComplaintTextEmbedding,
    complaint_text_embedder_from_environment,
    complaint_text_of,
)
from ai_microservice.text_preprocessing.arabic_text_normalizer import normalize_arabic_text

logger = logging.getLogger(__name__)


def build_priority_level_selector(normalize_arabic_text: Callable[[str], str]) -> PriorityLevelSelector:
    """The rule list is the only place to change when a new way of choosing a priority level is added (OCP)."""
    return PriorityLevelSelector(
        selection_rules=(
            TriggerKeywordPriorityRule(normalize_arabic_text),
            ComplaintTypePriorityRule(),  # D17
            UrgencyScoreThresholdPriorityRule(),
        )
    )


DepartmentClassifierChoice = Callable[[str, tuple[ActiveDepartmentSnapshot, ...]], DepartmentClassifier]
"""(tenant slug, its active departments) → the classifier for this tenant's complaint."""

ComplaintDetailExtractor = Callable[[str, str], list[ExtractedComplaintDetail]]
"""(complaint title, complaint description), as written → the details they mention (FR-40)."""


class ComplaintAnalysisPipeline:
    def __init__(
        self,
        normalize_text: Callable[[str], str],
        department_classifier_for: DepartmentClassifierChoice,
        urgency_score_estimator: UrgencyScoreEstimator,
        priority_level_selector: PriorityLevelSelector,
        text_embedder: ComplaintTextEmbedder | None = None,
        detail_extractor: ComplaintDetailExtractor | None = None,
        sentiment_intensity_estimator: SentimentIntensityEstimator | None = None,
    ) -> None:
        self._normalize_text = normalize_text
        self._department_classifier_for = department_classifier_for
        self._urgency_score_estimator = urgency_score_estimator
        self._priority_level_selector = priority_level_selector
        self._text_embedder = text_embedder
        self._detail_extractor = detail_extractor
        self._sentiment_intensity_estimator = sentiment_intensity_estimator

    def analyse_complaint(self, complaint_created: ComplaintCreated) -> AIAnalysisCompleted:
        context = complaint_created.analysis_context
        normalized_text = complaint_text_of(
            complaint_created.complaint_title, complaint_created.complaint_description, self._normalize_text
        )
        extracted_details_fields = self._extracted_details_fields(complaint_created)
        classifier = self._department_classifier_for(complaint_created.tenant_slug, context.active_departments)
        scores = classifier.score_departments(normalized_text, context.active_departments)
        department = decide_department(scores, context.ai_analysis_settings.classification_confidence_threshold)
        sentiment_intensity = self._sentiment_intensity_of(complaint_created)
        priority = self._priority_level_selector.select_priority_level(
            PriorityAssessmentInput(
                normalized_complaint_text=normalized_text,
                urgency_score=self._urgency_score_estimator.estimate_urgency_score(normalized_text, sentiment_intensity),
                tenant_priority_levels=context.priority_levels,
                complaint_type_priority_level_id=context.complaint_type_priority_level_id,
            )
        )
        return AIAnalysisCompleted(
            tenant_id=complaint_created.tenant_id,
            complaint_id=complaint_created.complaint_id,
            suggested_department_id=department.suggested_department_id,
            classification_confidence=department.classification_confidence,
            is_unclassified=department.is_unclassified,
            priority_level_id=priority.priority_level_id,
            priority_assessment_failed=priority.priority_assessment_failed,
            sentiment_intensity=sentiment_intensity,
            classifier_model_version=scores.classifier_model_version,
            **extracted_details_fields,
            **self._embedding_fields(complaint_created, normalized_text),
        )

    def _extracted_details_fields(self, complaint_created: ComplaintCreated) -> dict:
        if self._detail_extractor is None:
            return {}
        try:
            details = self._detail_extractor(complaint_created.complaint_title, complaint_created.complaint_description)
        except Exception:
            logger.exception("The detail extraction of complaint %s failed; published without it.", complaint_created.complaint_id)
            return {}
        return {"extracted_complaint_details": details}

    def _sentiment_intensity_of(self, complaint_created: ComplaintCreated) -> float | None:
        if self._sentiment_intensity_estimator is None:
            return None
        try:
            return self._sentiment_intensity_estimator.estimate_sentiment_intensity(
                f"{complaint_created.complaint_title}\n{complaint_created.complaint_description}"
            )
        except Exception:
            logger.exception(
                "The sentiment provider failed for complaint %s; the priority is assessed without it.",
                complaint_created.complaint_id,
            )
            return None

    def _embedding_fields(self, complaint_created: ComplaintCreated, normalized_text: str) -> dict:
        if self._text_embedder is None:
            return {}
        try:
            embedding: ComplaintTextEmbedding = self._text_embedder.embed(normalized_text)
        except Exception:
            logger.exception("The text embedding of complaint %s failed; published without it.", complaint_created.complaint_id)
            return {}
        return {"complaint_text_embedding": embedding.values, "complaint_text_embedding_encoder": embedding.encoder_name}


def build_complaint_analysis_pipeline() -> ComplaintAnalysisPipeline:
    selection = TenantClassifierSelection(
        TenantClassifierLayerCache(registry_path_from_environment()),
        classifier_without_layer=DepartmentDescriptionSimilarityClassifier(normalize_arabic_text),
    )
    return ComplaintAnalysisPipeline(
        normalize_text=normalize_arabic_text,
        department_classifier_for=selection.classifier_for,
        urgency_score_estimator=UrgencyScoreEstimator(normalize_arabic_text),
        priority_level_selector=build_priority_level_selector(normalize_arabic_text),
        text_embedder=complaint_text_embedder_from_environment(),
        detail_extractor=extract_complaint_details,
        sentiment_intensity_estimator=sentiment_intensity_estimator_from_environment(),
    )
