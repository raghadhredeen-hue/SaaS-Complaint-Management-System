"""Message Broker (ADR-004): the integration events between Core Service and AI Microservice, and their transport.

The architecture's three queues each have a file of this name:
- `complaint_created.py`: `ComplaintCreated`, the event of the `complaint_created` FIFO queue;
- `ai_analysis_completed.py`: `AIAnalysisCompleted`, the event of the `ai_analysis_completed` FIFO queue;
- `dead_letter_queue.py`: the queue that receives the rejected messages of both.

This package is the only place where the events and their snapshots are defined; both services import
from here and neither redefines a field. The transport (`integration_event_publisher.py`,
`integration_event_consumer.py`, `messaging_topology_declaration.py`) knows queues, not what the events mean.
"""

from message_broker.ai_analysis_completed import (
    AIAnalysisCompleted,
    ExtractedComplaintDetail,
    ExtractedComplaintDetailKind,
)
from message_broker.ai_analysis_settings_snapshot import AiAnalysisSettingsSnapshot
from message_broker.complaint_created import (
    ActiveDepartmentSnapshot,
    CatalogItemSnapshot,
    ComplaintAnalysisContext,
    ComplaintCreated,
)
from message_broker.complaint_text_embedding import (
    ComplaintTextEmbeddingComputed,
    ComplaintTextEmbeddingRequested,
)
from message_broker.dead_letter_queue import dead_letter_queue_name_for
from message_broker.event_routing_names import (
    event_type_name_for,
    event_type_named,
    queue_name_for,
)
from message_broker.integration_event_consumer import consume_integration_events, consume_integration_events_of
from message_broker.integration_event_publisher import (
    DisabledIntegrationEventPublisher,
    IntegrationEventPublisher,
    RabbitMqIntegrationEventPublisher,
)
from message_broker.messaging_topology_declaration import declare_integration_event_queues
from message_broker.priority_level_snapshot import PriorityLevelSnapshot

__all__ = [
    "AIAnalysisCompleted",
    "ActiveDepartmentSnapshot",
    "AiAnalysisSettingsSnapshot",
    "CatalogItemSnapshot",
    "ComplaintAnalysisContext",
    "ComplaintCreated",
    "ComplaintTextEmbeddingComputed",
    "ComplaintTextEmbeddingRequested",
    "DisabledIntegrationEventPublisher",
    "ExtractedComplaintDetail",
    "ExtractedComplaintDetailKind",
    "IntegrationEventPublisher",
    "PriorityLevelSnapshot",
    "RabbitMqIntegrationEventPublisher",
    "consume_integration_events",
    "consume_integration_events_of",
    "dead_letter_queue_name_for",
    "declare_integration_event_queues",
    "event_type_name_for",
    "event_type_named",
    "queue_name_for",
]
