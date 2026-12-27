"""In-process domain events (ADR-007).

A use case dispatches an event; it never calls the audit log or the
notifications itself (SRP). Subscribers are of two kinds:
- in-transaction: run at once, inside the same database transaction, so what
  they write is saved with the change or not at all. The audit log and the
  email outbox are written this way (the outbox's relay sends the emails later);
- after-commit: queued, and run only after the transaction commits, so nothing
  is published for a change that was rolled back (the request to the AI
  Microservice). The change is already committed then, so a failing
  after-commit subscriber is logged and the others still run: it never turns a
  saved change into an error response.

One `DomainEventDispatcher` lives for one unit of work (one request or one
consumed message). New reactions are new subscriptions; the use case that
dispatches the event does not change (OCP).
"""

import logging
from collections import defaultdict
from collections.abc import Callable

logger = logging.getLogger(__name__)

DomainEventSubscriber = Callable[[object], None]


class DomainEventSubscriptions:
    def __init__(self) -> None:
        self._in_transaction: dict[type, list[DomainEventSubscriber]] = defaultdict(list)
        self._after_commit: dict[type, list[DomainEventSubscriber]] = defaultdict(list)
        self._dispatcher: "DomainEventDispatcher | None" = None  # the unit of work's, once it is built

    def subscribe_in_transaction(self, event_type: type, subscriber: DomainEventSubscriber) -> None:
        self._in_transaction[event_type].append(subscriber)

    def subscribe_after_commit(self, event_type: type, subscriber: DomainEventSubscriber) -> None:
        self._after_commit[event_type].append(subscriber)

    def in_transaction_subscribers_of(self, event: object) -> list[DomainEventSubscriber]:
        return list(self._in_transaction.get(type(event), ()))

    def after_commit_subscribers_of(self, event: object) -> list[DomainEventSubscriber]:
        return list(self._after_commit.get(type(event), ()))


class DomainEventDispatcher:
    def __init__(self, subscriptions: DomainEventSubscriptions) -> None:
        self._subscriptions = subscriptions
        subscriptions._dispatcher = self
        self._waiting_for_commit: list[tuple[DomainEventSubscriber, object]] = []

    def dispatch(self, event: object) -> None:
        for subscriber in self._subscriptions.in_transaction_subscribers_of(event):
            subscriber(event)
        for subscriber in self._subscriptions.after_commit_subscribers_of(event):
            self._waiting_for_commit.append((subscriber, event))

    def run_after_commit_subscribers(self) -> None:
        waiting, self._waiting_for_commit = self._waiting_for_commit, []
        for subscriber, event in waiting:
            try:
                subscriber(event)
            except Exception:
                logger.exception("After-commit subscriber failed for %s.", type(event).__name__)

    def discard_after_commit_subscribers(self) -> None:
        self._waiting_for_commit = []


class FollowUpEventDispatch:
    """For a subscriber whose reaction is itself a change, with its own event (the due date that follows a
    priority level, FR-34): the follow-up goes through the unit of work's dispatcher, so its subscribers
    (the audit log) run as for any event, in the same transaction."""

    def __init__(self, subscriptions: DomainEventSubscriptions) -> None:
        self._subscriptions = subscriptions

    def dispatch(self, event: object) -> None:
        dispatcher = self._subscriptions._dispatcher
        if dispatcher is None:
            raise RuntimeError("No dispatcher was built from these subscriptions yet.")
        dispatcher.dispatch(event)

