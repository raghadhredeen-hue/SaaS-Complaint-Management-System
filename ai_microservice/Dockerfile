# AI Microservice (ADR-008): consumes analysis requests from RabbitMQ and publishes the results.
#
# Build from the repository root:  docker build -f ai_microservice/Dockerfile .
#
# The tenants' classifier layers are not in the image: deployment/docker-compose.yml mounts a volume
# with the registry and the layers, and names the registry in TENANT_CLASSIFIER_MODEL_REGISTRY.
# A registry that does not exist yet means no tenant has a layer (similarity with the departments).
# A layer trained on AraBERT needs torch and transformers (the `arabert` extra): torch comes from
# PyTorch's CPU-only index first, so pip does not pull the much larger CUDA build. AraBERT itself
# is downloaded at the first complaint of such a tenant, into HF_HOME.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY message_broker message_broker
COPY ai_microservice ai_microservice

RUN pip install --index-url https://download.pytorch.org/whl/cpu torch \
 && pip install ./message_broker -e "./ai_microservice[arabert]" \
 && useradd --system --uid 10002 --no-create-home ai \
 && mkdir -p /var/lib/complaints/classifier-models /var/lib/complaints/huggingface \
 && chown ai /var/lib/complaints/classifier-models /var/lib/complaints/huggingface

ENV TENANT_CLASSIFIER_MODEL_REGISTRY=/var/lib/complaints/classifier-models/tenant_classifier_model_registry.yaml \
    HF_HOME=/var/lib/complaints/huggingface

USER ai
WORKDIR /app

CMD ["python", "-m", "ai_microservice.microservice_entrypoint"]
