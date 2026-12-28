"""Consuming integration events one at a time (ADR-004).

`prefetch_count = 1`: each consumer process holds one message, so several
processes share the queue (competing consumers). A message is acknowledged
only after the handler returns. A message the handler cannot process is
rejected without requeue, so it moves to the dead-letter queue instead of
blocking the queue forever.

A queue carries more than one event type (see `event_routing_names`), so each
queue is consumed once and every message goes to the handler of the event it
names. A message whose event this process has no handler for is rejected too.
"""

import logging
from collections.abc import Callable, Mapping
from typing import Any, TypeVar

import pika
from pydantic import BaseModel, ValidationError

from message_broker.event_routing_names import event_type_named
from message_broker.messaging_topology_declaration import declare_integration_event_queues

logger = logging.getLogger(__name__)
EventType = TypeVar("EventType", bound=BaseModel)


def consume_integration_events(
    message_broker_url: str, event_type: type[EventType], handle_event: Callable[[EventType], None]
) -> None:
    consume_integration_events_of(message_broker_url, {event_type: handle_event})


def consume_integration_events_of(
    message_broker_url: str, handlers: Mapping[type[BaseModel], Callable[[Any], None]]
) -> None:
    """Consumes several event types in one process on one channel, one consumer per queue (still one message at a time)."""
    connection = pika.BlockingConnection(pika.URLParameters(message_broker_url))
    channel = connection.channel()
    channel.basic_qos(prefetch_count=1)
    handlers_by_queue: dict[str, dict[type[BaseModel], Callable[[Any], None]]] = {}
    for event_type, handle_event in handlers.items():
        queue_name = declare_integration_event_queues(channel, event_type)
        handlers_by_queue.setdefault(queue_name, {})[event_type] = handle_event
    for queue_name, queue_handlers in handlers_by_queue.items():
        channel.basic_consume(queue=queue_name, on_message_callback=_message_handler(queue_name, queue_handlers))
    try:
        channel.start_consuming()
    finally:
        connection.close()


def _message_handler(queue_name: str, handlers: Mapping[type[BaseModel], Callable[[Any], None]]):
    def on_message(channel, method, properties, body: bytes) -> None:
        event_type = event_type_named(queue_name, getattr(properties, "type", None))
        if event_type not in handlers:
            logger.error("No handler on %s for event %r; moved to the dead-letter queue.", queue_name, getattr(properties, "type", None))
            channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
            return
        try:
            handlers[event_type](event_type.model_validate_json(body))
        except ValidationError:
            logger.exception("Malformed %s message; moved to the dead-letter queue.", event_type.__name__)
            channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        except Exception:
            logger.exception("Handling %s failed; moved to the dead-letter queue.", event_type.__name__)
            channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        else:
            channel.basic_ack(delivery_tag=method.delivery_tag)

    return on_message
