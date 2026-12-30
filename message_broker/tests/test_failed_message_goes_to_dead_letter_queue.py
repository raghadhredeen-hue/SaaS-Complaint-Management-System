"""Needs a running RabbitMQ: set MESSAGE_BROKER_URL (for example amqp://guest:guest@localhost:5672/)."""

import os
import threading
from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_message_broker


@pytest.fixture
def message_broker_url() -> str:
    url = os.environ.get("MESSAGE_BROKER_URL")
    if not url:
        pytest.skip("MESSAGE_BROKER_URL is not set.")
    return url


def test_a_message_the_handler_rejects_ends_in_the_dead_letter_queue(message_broker_url) -> None:
    import pika

    from message_broker import (
        AIAnalysisCompleted,
        RabbitMqIntegrationEventPublisher,
        consume_integration_events,
        dead_letter_queue_name_for,
    )

    event = AIAnalysisCompleted(
        tenant_id=uuid4(), complaint_id=uuid4(), is_unclassified=True, priority_level_id=uuid4(),
        priority_assessment_failed=True,
    )
    RabbitMqIntegrationEventPublisher(message_broker_url).publish_integration_event(event)

    def failing_handler(_event: AIAnalysisCompleted) -> None:
        raise RuntimeError("cannot process")

    consumer = threading.Thread(
        target=consume_integration_events, args=(message_broker_url, AIAnalysisCompleted, failing_handler), daemon=True
    )
    consumer.start()
    consumer.join(timeout=3)

    connection = pika.BlockingConnection(pika.URLParameters(message_broker_url))
    try:
        _, _, body = connection.channel().basic_get(dead_letter_queue_name_for(AIAnalysisCompleted), auto_ack=True)
    finally:
        connection.close()
    assert body is not None and AIAnalysisCompleted.model_validate_json(body) == event
