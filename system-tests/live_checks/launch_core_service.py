"""The Core Service for the live checks, on 127.0.0.1:8000, with the forms' MongoDB in memory (mongomock), so the
checks never touch the real MongoDB.

Mode "in-process" (default): the real AI pipeline runs inside this process instead of RabbitMQ
(ComplaintCreated -> the ai_microservice pipeline -> the same function the result consumer runs).
Mode "broker": events go to RabbitMQ (MESSAGE_BROKER_URL); the AI Microservice and the result consumer run apart.
Usage: python launch_core_service.py [in-process|broker]
"""

import logging
import sys

from live_check_common import CORE_PORT, PROJECT_ROOT

sys.path.insert(0, str(PROJECT_ROOT))
logging.basicConfig(level=logging.INFO)

import uvicorn  # noqa: E402

from core_service.application_factory import create_app  # noqa: E402
from core_service.application_settings import ApplicationSettings  # noqa: E402
from core_service.tests.database_fixtures.document_database import in_memory_document_database  # noqa: E402

mode = sys.argv[1] if len(sys.argv) > 1 else "in-process"
settings = ApplicationSettings.from_environment()
publisher = None

if mode == "in-process":
    from ai_microservice.complaint_analysis_pipeline import build_complaint_analysis_pipeline
    from core_service.ai_analysis_result_consumer_entrypoint import apply_ai_analysis_result_in_its_tenant
    from core_service.background_process_runtime import BackgroundProcessRuntime

    runtime = BackgroundProcessRuntime.from_settings(settings)
    pipeline = build_complaint_analysis_pipeline()

    class InProcessAiMicroservice:
        def publish_integration_event(self, complaint_created) -> None:
            result = pipeline.analyse_complaint(complaint_created)
            logging.info("AI result for %s: department=%s confidence=%s unclassified=%s level=%s",
                         complaint_created.complaint_id, result.suggested_department_id,
                         result.classification_confidence, result.is_unclassified, result.priority_level_id)
            apply_ai_analysis_result_in_its_tenant(runtime, result)

    publisher = InProcessAiMicroservice()

uvicorn.run(
    create_app(settings, integration_event_publisher=publisher, tenant_document_database=in_memory_document_database()),
    host="127.0.0.1", port=CORE_PORT, log_level="warning",
)
