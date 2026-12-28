"""Publishes `ComplaintCreated` to the AI Microservice after the submission commits (ADR-004).

Publishing after the commit means the AI Microservice never receives a
complaint that was rolled back. If publishing fails, the complaint is still
saved; `overdue_analysis_recovery.py` gives it the fallback priority later.
"""

from message_broker import IntegrationEventPublisher

from core_service.complaint_lifecycle.complaint_domain_events import ComplaintAnalysisRequested
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventSubscriptions


def subscribe_analysis_request_publishing(
    subscriptions: DomainEventSubscriptions, integration_event_publisher: IntegrationEventPublisher
) -> None:
    def publish_complaint_created(analysis_requested: ComplaintAnalysisRequested) -> None:
        integration_event_publisher.publish_integration_event(analysis_requested.complaint_created)

    subscriptions.subscribe_after_commit(ComplaintAnalysisRequested, publish_complaint_created)
