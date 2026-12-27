"""Stores a submitted complaint's form answers in the Document Database, after the complaint commits (FR-09).

The complaint (PostgreSQL) and its answers (Document Database) share no transaction. The owner
chose the order: the complaint first, then its answers. So nothing is written to the Document
Database for a complaint that was rolled back; but if this write fails, the complaint stays
saved without its answers, and the failure is logged (an after-commit subscriber never turns
a saved complaint into an error response).
"""

from core_service.complaint_lifecycle.complaint_domain_events import ComplaintFormAnswersSubmitted
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventSubscriptions
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintFormAnswersWriter,
)


def subscribe_complaint_form_answers_storage(
    subscriptions: DomainEventSubscriptions, complaint_form_answers_writer: ComplaintFormAnswersWriter
) -> None:
    def store_answers(submitted: ComplaintFormAnswersSubmitted) -> None:
        complaint_form_answers_writer.add_complaint_form_answers(submitted.complaint_id, submitted.form_answers)

    subscriptions.subscribe_after_commit(ComplaintFormAnswersSubmitted, store_answers)
