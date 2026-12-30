"""The consumer's own rules, with a stand-in channel (no RabbitMQ needed; the real broker test is separate).

- one message at a time (`prefetch_count = 1`);
- acknowledged only after the handler returns;
- a malformed message, or one the handler fails on, is rejected without requeue,
  so RabbitMQ moves it to the dead-letter queue instead of redelivering it forever;
- the queue is declared durable with its dead-letter routing.
"""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from message_broker import AIAnalysisCompleted, dead_letter_queue_name_for, integration_event_consumer, queue_name_for


class StandInChannel:
    def __init__(self, bodies: list[bytes]) -> None:
        self.bodies = bodies
        self.declared: dict[str, dict] = {}
        self.prefetch_count = None
        self.acknowledged: list[int] = []
        self.rejected: list[tuple[int, bool]] = []

    def basic_qos(self, prefetch_count: int) -> None:
        self.prefetch_count = prefetch_count

    def queue_declare(self, queue: str, durable: bool, arguments: dict | None = None) -> None:
        self.declared[queue] = {"durable": durable, "arguments": arguments or {}}

    def basic_consume(self, queue: str, on_message_callback) -> None:
        self.consumed_queue, self.on_message = queue, on_message_callback

    def start_consuming(self) -> None:
        for tag, body in enumerate(self.bodies, start=1):
            self.on_message(self, SimpleNamespace(delivery_tag=tag), None, body)

    def basic_ack(self, delivery_tag: int) -> None:
        self.acknowledged.append(delivery_tag)

    def basic_reject(self, delivery_tag: int, requeue: bool) -> None:
        self.rejected.append((delivery_tag, requeue))


@pytest.fixture
def run_consumer(monkeypatch):
    def run(bodies: list[bytes], handler) -> StandInChannel:
        channel = StandInChannel(bodies)
        connection = SimpleNamespace(channel=lambda: channel, close=lambda: None)
        monkeypatch.setattr(integration_event_consumer.pika, "BlockingConnection", lambda _parameters: connection)
        integration_event_consumer.consume_integration_events("amqp://stand-in/", AIAnalysisCompleted, handler)
        return channel

    return run


def _event_body() -> bytes:
    return AIAnalysisCompleted(
        tenant_id=uuid4(), complaint_id=uuid4(), is_unclassified=True, priority_level_id=uuid4(),
        priority_assessment_failed=False,
    ).model_dump_json().encode()


def test_a_handled_message_is_acknowledged_after_the_handler(run_consumer) -> None:
    handled = []

    channel = run_consumer([_event_body()], handled.append)

    assert len(handled) == 1 and channel.acknowledged == [1] and channel.rejected == []
    assert channel.prefetch_count == 1


def test_failed_and_malformed_messages_go_to_the_dead_letter_queue(run_consumer) -> None:
    def failing_handler(_event) -> None:
        raise RuntimeError("cannot process")

    channel = run_consumer([_event_body(), b"{not json"], failing_handler)

    assert channel.acknowledged == []
    assert channel.rejected == [(1, False), (2, False)]


def test_the_queue_is_durable_and_dead_letters_to_its_own_queue(run_consumer) -> None:
    channel = run_consumer([], lambda _event: None)

    queue, dead_letter = queue_name_for(AIAnalysisCompleted), dead_letter_queue_name_for(AIAnalysisCompleted)
    assert channel.consumed_queue == queue
    assert channel.declared[queue] == {
        "durable": True, "arguments": {"x-dead-letter-exchange": "", "x-dead-letter-routing-key": dead_letter},
    }
    assert channel.declared[dead_letter]["durable"] is True


class StandInChannelOfSeveralQueues(StandInChannel):
    """Holds one callback per queue; `start_consuming` delivers each queue's (event name, body) pairs to its callback."""

    def __init__(self, messages_by_queue: dict[str, list[tuple[str | None, bytes]]]) -> None:
        super().__init__([])
        self.messages_by_queue = messages_by_queue
        self.callbacks: dict[str, list[object]] = {}

    def basic_consume(self, queue: str, on_message_callback) -> None:
        self.callbacks.setdefault(queue, []).append(on_message_callback)

    def start_consuming(self) -> None:
        tag = 0
        for queue, messages in self.messages_by_queue.items():
            for event_type_name, body in messages:
                tag += 1
                (callback,) = self.callbacks[queue]
                callback(self, SimpleNamespace(delivery_tag=tag), SimpleNamespace(type=event_type_name), body)


def test_one_process_takes_both_events_of_a_queue_by_their_names(monkeypatch) -> None:
    """The result queue carries AIAnalysisCompleted and the computed embedding (FR-35): one consumer, sorted by the event name."""
    from message_broker import ComplaintTextEmbeddingComputed

    computed = ComplaintTextEmbeddingComputed(
        tenant_id=uuid4(), complaint_id=uuid4(), complaint_text_embedding=[1.0], embedding_encoder_name="token-hashing"
    )
    channel = StandInChannelOfSeveralQueues({
        "ai_analysis_completed": [
            ("AIAnalysisCompleted", _event_body()),
            ("ComplaintTextEmbeddingComputed", computed.model_dump_json().encode()),
            (None, _event_body()),
            ("ComplaintTextEmbeddingComputed", b"not json"),
            ("ComplaintCreated", _event_body()),
        ],
    })
    connection = SimpleNamespace(channel=lambda: channel, close=lambda: None)
    monkeypatch.setattr(integration_event_consumer.pika, "BlockingConnection", lambda _parameters: connection)
    results, embeddings = [], []

    integration_event_consumer.consume_integration_events_of(
        "amqp://stand-in/", {AIAnalysisCompleted: results.append, ComplaintTextEmbeddingComputed: embeddings.append}
    )

    assert (len(results), embeddings) == (2, [computed])
    assert channel.prefetch_count == 1
    assert (channel.acknowledged, channel.rejected) == ([1, 2, 3], [(4, False), (5, False)])
    assert list(channel.callbacks) == ["ai_analysis_completed"]
    assert set(channel.declared) == {"ai_analysis_completed", "dead_letter"}


def test_the_publisher_names_the_event_and_sends_it_to_its_queue(monkeypatch) -> None:
    from message_broker import (
        ComplaintTextEmbeddingRequested,
        RabbitMqIntegrationEventPublisher,
        integration_event_publisher,
    )

    published = []
    channel = StandInChannel([])
    channel.confirm_delivery = lambda: None
    channel.basic_publish = lambda **arguments: published.append(arguments)
    connection = SimpleNamespace(channel=lambda: channel, close=lambda: None)
    monkeypatch.setattr(integration_event_publisher.pika, "BlockingConnection", lambda _parameters: connection)
    requested = ComplaintTextEmbeddingRequested(tenant_id=uuid4(), complaint_id=uuid4(), complaint_title="t", complaint_description="d")

    RabbitMqIntegrationEventPublisher("amqp://stand-in/").publish_integration_event(requested)

    (message,) = published
    assert (message["routing_key"], message["properties"].type) == ("complaint_created", "ComplaintTextEmbeddingRequested")
    assert ComplaintTextEmbeddingRequested.model_validate_json(message["body"]) == requested
    assert channel.declared["complaint_created"]["arguments"]["x-dead-letter-routing-key"] == "dead_letter"
