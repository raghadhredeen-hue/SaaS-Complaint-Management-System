"""Declares the durable FIFO queue of an event type, whose rejected messages go to the one dead-letter queue (ADR-004, D10).

Declaring is idempotent, so the publisher and every consumer declare before use.
"""

import pika
from pydantic import BaseModel

from message_broker.dead_letter_queue import dead_letter_queue_name_for
from message_broker.event_routing_names import queue_name_for


def declare_integration_event_queues(channel: pika.adapters.blocking_connection.BlockingChannel, event_type: type[BaseModel]) -> str:
    queue_name = queue_name_for(event_type)
    dead_letter_queue_name = dead_letter_queue_name_for(event_type)
    channel.queue_declare(queue=dead_letter_queue_name, durable=True)
    channel.queue_declare(
        queue=queue_name,
        durable=True,
        arguments={"x-dead-letter-exchange": "", "x-dead-letter-routing-key": dead_letter_queue_name},
    )
    return queue_name
