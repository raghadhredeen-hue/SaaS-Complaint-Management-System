# Commands named in docs/architecture/SOURCE_CODE_LAYOUT.md (section 2) and in the entrypoint docstrings.
# The database settings come from the environment (see README.md, "Run it locally").

PYTHON ?= python3
# The repository root: the packages core_service, ai_microservice, message_broker, connection_pooler, database_middleware.
PYTHONPATH_ALL := $(CURDIR)
export PYTHONPATH := $(PYTHONPATH_ALL)

.PHONY: migrate-all-tenant-databases seed-demo-tenants request-missing-complaint-text-embeddings run-core-service run-web-application export-openapi-schema generate-api-client test-all

migrate-all-tenant-databases:
	$(PYTHON) -m core_service.tenant_database_migration_entrypoint

seed-demo-tenants:
	$(PYTHON) -m core_service.demo_tenants_seeding_entrypoint

request-missing-complaint-text-embeddings:
	$(PYTHON) -m core_service.complaint_text_embedding_request_entrypoint

run-core-service:
	$(PYTHON) -m uvicorn core_service.http_server_entrypoint:application --host 127.0.0.1 --port 8000

run-web-application:
	cd web_application && npm run dev

export-openapi-schema:
	mkdir -p build && $(PYTHON) -m core_service.openapi_schema_export_entrypoint > build/openapi.json

generate-api-client: export-openapi-schema
	cd web_application && npm run generate-api-client

test-all:
	cd message_broker && $(PYTHON) -m pytest -q
	cd connection_pooler && $(PYTHON) -m pytest -q
	cd database_middleware && $(PYTHON) -m pytest -q
	cd core_service && $(PYTHON) -m pytest -q
	cd ai_microservice && $(PYTHON) -m pytest -q
	cd department-classifier-training && $(PYTHON) -m pytest -q
	cd web_application && npm run type-check
