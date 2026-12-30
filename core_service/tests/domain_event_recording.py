"""A dispatcher for tests that records every audited domain event in the order it was dispatched.

Sprint 4 (automatic analysis): routing, priority and status transition events. The assignment's returns with the
complaint handling (Sprint 5).
"""

from core_service.complaint_lifecycle.complaint_domain_events import (
    ComplaintPriorityLevelAssigned,
    ComplaintRoutedToDepartment,
    ComplaintStatusTransitionRecorded,
)
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)

RECORDED_EVENT_TYPES = (
    ComplaintRoutedToDepartment,
    ComplaintPriorityLevelAssigned,
    ComplaintStatusTransitionRecorded,
)


def dispatcher_recording_every_event(recorded_events: list[object]) -> DomainEventDispatcher:
    subscriptions = DomainEventSubscriptions()
    for event_type in RECORDED_EVENT_TYPES:
        subscriptions.subscribe_in_transaction(event_type, recorded_events.append)
    return DomainEventDispatcher(subscriptions)
