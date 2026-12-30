"""CLI: writes the OpenAPI schema the frontend client is generated from (`make generate-api-client`, see the Makefile).

No database is contacted: the application is built with placeholder settings,
because the schema depends only on the routes and DTOs.
"""

import json
import sys

from message_broker import DisabledIntegrationEventPublisher

from core_service.application_factory import create_app
from core_service.application_settings import ApplicationSettings

PLACEHOLDER_SETTINGS = ApplicationSettings(
    directory_database_url="postgresql+psycopg://placeholder/directory",
    tenant_database_url_template="postgresql+psycopg://placeholder/{database_name}",
    access_token_signing_key="placeholder-signing-key-used-only-for-the-schema",
    document_database_url="mongodb://placeholder:27017",  # the client connects on first use: never here
)


def openapi_schema() -> dict:
    return create_app(PLACEHOLDER_SETTINGS, integration_event_publisher=DisabledIntegrationEventPublisher()).openapi()


if __name__ == "__main__":
    json.dump(openapi_schema(), sys.stdout, ensure_ascii=False, indent=2)
