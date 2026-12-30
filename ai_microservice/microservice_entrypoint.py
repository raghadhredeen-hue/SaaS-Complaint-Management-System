"""Starts the AI Microservice consumer: `python -m ai_microservice.microservice_entrypoint` (needs MESSAGE_BROKER_URL).

One process consumes `ComplaintCreated` (analysis, with the text embedding) and
`ComplaintTextEmbeddingRequested` (the embedding alone, for older complaints, FR-35).
Run several processes to share the queues (competing consumers, prefetch 1).
"""

import logging
import os

from message_broker import (
    ComplaintCreated,
    ComplaintTextEmbeddingRequested,
    RabbitMqIntegrationEventPublisher,
    consume_integration_events_of,
)

from ai_microservice.complaint_analysis_pipeline import build_complaint_analysis_pipeline
from ai_microservice.complaint_created_consumer import handle_complaint_created
from ai_microservice.similarity_embedding.complaint_text_embedding import (
    complaint_text_embedder_from_environment,
    embedding_computed_for,
)
from ai_microservice.text_preprocessing.arabic_text_normalizer import normalize_arabic_text


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    message_broker_url = os.environ.get("MESSAGE_BROKER_URL")
    if not message_broker_url:
        raise SystemExit("MESSAGE_BROKER_URL is required.")
    pipeline = build_complaint_analysis_pipeline()
    embedder = complaint_text_embedder_from_environment()
    publisher = RabbitMqIntegrationEventPublisher(message_broker_url)
    consume_integration_events_of(message_broker_url, {
        ComplaintCreated: lambda event: handle_complaint_created(event, pipeline, publisher),
        ComplaintTextEmbeddingRequested: lambda requested: publisher.publish_integration_event(
            embedding_computed_for(requested, embedder, normalize_arabic_text)
        ),
    })


if __name__ == "__main__":
    main()
