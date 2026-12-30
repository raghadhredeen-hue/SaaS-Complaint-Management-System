"""Handles one `ComplaintCreated`: analyse it, then publish the one `AIAnalysisCompleted` (ADR-008)."""

import logging

from message_broker import ComplaintCreated, IntegrationEventPublisher

from ai_microservice.complaint_analysis_pipeline import ComplaintAnalysisPipeline

logger = logging.getLogger(__name__)


def handle_complaint_created(
    complaint_created: ComplaintCreated,
    pipeline: ComplaintAnalysisPipeline,
    integration_event_publisher: IntegrationEventPublisher,
) -> None:
    result = pipeline.analyse_complaint(complaint_created)
    logger.info(
        "Complaint %s of %s analysed by %s: %s.",
        complaint_created.complaint_id, complaint_created.tenant_slug, result.classifier_model_version,
        "unclassified" if result.is_unclassified else f"department {result.suggested_department_id}",
    )
    integration_event_publisher.publish_integration_event(result)
