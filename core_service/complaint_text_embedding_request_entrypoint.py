"""One-off job: asks the AI Microservice for the text embedding of every complaint that has none (FR-35).

For the complaints submitted before the embeddings existed. Run once, with the AI
Microservice and the result consumer running: `make request-missing-complaint-text-embeddings`
(needs MESSAGE_BROKER_URL). Only the embedding comes back; no department or priority changes.
Running it again requests only what is still missing. Each tenant is handled on its own;
a failure in one tenant does not stop the others.
"""

import logging

from message_broker import IntegrationEventPublisher

from core_service.application_factory import integration_event_publisher_for
from core_service.application_settings import ApplicationSettings
from core_service.background_process_runtime import BackgroundProcessRuntime
from core_service.event_publisher_consumer.event_publisher_consumer_dependencies import (
    missing_complaint_text_embedding_requests_for,
)

logger = logging.getLogger(__name__)


def request_missing_complaint_text_embeddings_of_every_tenant(
    runtime: BackgroundProcessRuntime, integration_event_publisher: IntegrationEventPublisher
) -> dict[str, int]:
    requested_by_tenant: dict[str, int] = {}
    for tenant in runtime.active_tenants():
        try:
            with runtime.unit_of_work_for(tenant) as unit:
                requested_by_tenant[tenant.tenant_slug] = missing_complaint_text_embedding_requests_for(
                    unit.session, integration_event_publisher
                ).request_missing_embeddings(tenant)
        except Exception:
            logger.exception("Requesting the missing embeddings failed for tenant %s.", tenant.tenant_slug)
    return requested_by_tenant


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = ApplicationSettings.from_environment()
    if not settings.message_broker_url:
        raise SystemExit("MESSAGE_BROKER_URL is required to request the embeddings from the AI Microservice.")
    runtime = BackgroundProcessRuntime.from_settings(settings)
    publisher = integration_event_publisher_for(settings)
    for tenant_slug, count in request_missing_complaint_text_embeddings_of_every_tenant(runtime, publisher).items():
        logger.info("%s: %d embedding(s) requested.", tenant_slug, count)


if __name__ == "__main__":
    main()
