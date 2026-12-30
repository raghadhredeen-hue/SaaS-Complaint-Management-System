"""The queue names of the integration events (ADR-004): the only definition.

As the architecture diagram shows, there are two durable FIFO queues and one
dead-letter queue:

- `complaint_created` carries what goes to the AI Microservice: `ComplaintCreated`
  and the embedding request of an older complaint (`ComplaintTextEmbeddingRequested`, FR-35);
- `ai_analysis_completed` carries what comes back to Core Service: `AIAnalysisCompleted`
  and the computed embedding (`ComplaintTextEmbeddingComputed`);
- `dead_letter` receives the messages of both queues that could not be processed
  (its name is in `dead_letter_queue.py`).

Each message names its event type (the AMQP `type` property). A message without
a name, published before names were sent, is the queue's own event.
Core Service and the AI Microservice both take the names from here.
"""

from pydantic import BaseModel

from message_broker.ai_analysis_completed import AIAnalysisCompleted
from message_broker.complaint_created import ComplaintCreated
from message_broker.complaint_text_embedding import (
    ComplaintTextEmbeddingComputed,
    ComplaintTextEmbeddingRequested,
)

COMPLAINT_CREATED_QUEUE_NAME = "complaint_created"
AI_ANALYSIS_COMPLETED_QUEUE_NAME = "ai_analysis_completed"

QUEUE_NAME_BY_EVENT_TYPE: dict[type[BaseModel], str] = {
    ComplaintCreated: COMPLAINT_CREATED_QUEUE_NAME,
    ComplaintTextEmbeddingRequested: COMPLAINT_CREATED_QUEUE_NAME,
    AIAnalysisCompleted: AI_ANALYSIS_COMPLETED_QUEUE_NAME,
    ComplaintTextEmbeddingComputed: AI_ANALYSIS_COMPLETED_QUEUE_NAME,
}
QUEUE_OWN_EVENT_TYPE: dict[str, type[BaseModel]] = {
    COMPLAINT_CREATED_QUEUE_NAME: ComplaintCreated,
    AI_ANALYSIS_COMPLETED_QUEUE_NAME: AIAnalysisCompleted,
}


def queue_name_for(event_type: type[BaseModel]) -> str:
    return QUEUE_NAME_BY_EVENT_TYPE[event_type]


def event_type_name_for(event_type: type[BaseModel]) -> str:
    return event_type.__name__


def event_type_named(queue_name: str, event_type_name: str | None) -> type[BaseModel] | None:
    """The event type a message on `queue_name` carries, or None when that queue does not carry it."""
    if not event_type_name:
        return QUEUE_OWN_EVENT_TYPE.get(queue_name)
    for event_type, event_queue_name in QUEUE_NAME_BY_EVENT_TYPE.items():
        if event_queue_name == queue_name and event_type_name_for(event_type) == event_type_name:
            return event_type
    return None
