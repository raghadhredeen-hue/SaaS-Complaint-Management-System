"""Publishing integration events (ADR-004).

`IntegrationEventPublisher` is what Core Service and the AI Microservice depend
on (DIP). `RabbitMqIntegrationEventPublisher` sends persistent messages to the
event's durable queue, named by the event type (AMQP `type` property) because
a queue carries more than one event. `DisabledIntegrationEventPublisher` is used when no
broker is configured: it sends nothing and says so in the log; the overdue
analysis recovery then gives the complaint its fallback priority.
"""

import logging
from typing import Protocol

import pika
from pydantic import BaseModel

from message_broker.event_routing_names import event_type_name_for
from message_broker.messaging_topology_declaration import declare_integration_event_queues

logger = logging.getLogger(__name__)


class IntegrationEventPublisher(Protocol):
    def publish_integration_event(self, event: BaseModel) -> None: ...


class RabbitMqIntegrationEventPublisher:
    def __init__(self, message_broker_url: str) -> None:
        self._connection_parameters = pika.URLParameters(message_broker_url)

    def publish_integration_event(self, event: BaseModel) -> None:
        connection = pika.BlockingConnection(self._connection_parameters)
        try:
            channel = connection.channel()
            channel.confirm_delivery()
            queue_name = declare_integration_event_queues(channel, type(event))
            channel.basic_publish(
                exchange="",
                routing_key=queue_name,
                body=event.model_dump_json().encode("utf-8"),
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=pika.DeliveryMode.Persistent,
                    type=event_type_name_for(type(event)),
                ),
                mandatory=True,
            )
        finally:
            connection.close()


class DisabledIntegrationEventPublisher:
    def publish_integration_event(self, event: BaseModel) -> None:
        logger.warning("No message broker is configured (MESSAGE_BROKER_URL): %s was not published.", type(event).__name__)
