# Core Service: the HTTP API, and the background processes that share its code
# (AI result consumer, email relay, overdue-analysis job, migrations and demo seeding).
# Each service in deployment/docker-compose.yml runs this image with its own command.
#
# Build from the repository root:  docker build -f core_service/Dockerfile .
#
# The code finds domain-enum-labels, deployment/demo_tenants.yaml and the migrations of data_layer
# by their place in the repository. So the image keeps the repository layout under /app and installs
# core_service in editable mode. The processes run from /app, outside the package folder.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY message_broker message_broker
COPY connection_pooler connection_pooler
COPY database_middleware database_middleware
COPY data_layer data_layer
COPY domain-enum-labels domain-enum-labels
COPY deployment/demo_tenants.yaml deployment/demo_tenants.yaml
COPY core_service core_service

RUN pip install ./message_broker ./connection_pooler ./database_middleware -e ./core_service \
 && useradd --system --uid 10001 --no-create-home core \
 && mkdir -p /var/lib/complaints/tenant-files \
 && chown core /var/lib/complaints/tenant-files

# The complaints' attachments and the tenants' logos: a volume in docker-compose.yml.
ENV TENANT_FILE_STORAGE_DIRECTORY=/var/lib/complaints/tenant-files

USER core
WORKDIR /app
EXPOSE 8000

# Behind nginx: the client's address comes from X-Forwarded-For (the registration limit, FR-01).
# Only nginx reaches this port (it is not published in docker-compose.yml).
CMD ["python", "-m", "uvicorn", "core_service.http_server_entrypoint:application", \
     "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
