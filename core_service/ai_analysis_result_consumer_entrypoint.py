"""Separate process: consumes `AIAnalysisCompleted` and applies each result to its tenant's complaint (FR-12, FR-13).

It also consumes `ComplaintTextEmbeddingComputed`: the embeddings of older complaints computed on
request (FR-35), stored the same way as the embedding a result carries.
Run: `python -m core_service.ai_analysis_result_consumer_entrypoint` (needs MESSAGE_BROKER_URL).
A message whose tenant is unknown or suspended raises, so it goes to the
dead-letter queue instead of being lost silently.
"""

import logging

from message_broker import AIAnalysisCompleted, ComplaintTextEmbeddingComputed, consume_integration_events_of

from core_service.application_settings import ApplicationSettings
from core_service.background_process_runtime import BackgroundProcessRuntime
from core_service.event_publisher_consumer.event_publisher_consumer_dependencies import (
    ai_analysis_result_application_for,
    complaint_text_embedding_storage_for,
)


def apply_ai_analysis_result_in_its_tenant(runtime: BackgroundProcessRuntime, result: AIAnalysisCompleted) -> None:
    with runtime.unit_of_work_for(runtime.resolve_tenant(result.tenant_id)) as unit:
        ai_analysis_result_application_for(unit.session, unit.domain_event_dispatcher).apply_ai_analysis_result(result)


def store_computed_embedding_in_its_tenant(runtime: BackgroundProcessRuntime, computed: ComplaintTextEmbeddingComputed) -> None:
    with runtime.unit_of_work_for(runtime.resolve_tenant(computed.tenant_id)) as unit:
        complaint_text_embedding_storage_for(unit.session).store_complaint_text_embedding(
            computed.complaint_id, computed.embedding_encoder_name, computed.complaint_text_embedding
        )


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = ApplicationSettings.from_environment()
    if not settings.message_broker_url:
        raise SystemExit("MESSAGE_BROKER_URL is required to consume AI analysis results.")
    runtime = BackgroundProcessRuntime.from_settings(settings)
    consume_integration_events_of(settings.message_broker_url, {
        AIAnalysisCompleted: lambda result: apply_ai_analysis_result_in_its_tenant(runtime, result),
        ComplaintTextEmbeddingComputed: lambda computed: store_computed_embedding_in_its_tenant(runtime, computed),
    })


if __name__ == "__main__":
    main()
