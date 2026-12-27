"""The Core Service for the live checks, on 127.0.0.1:8000, with the forms' MongoDB in memory (mongomock), so the
checks never touch the real MongoDB.

Sprint 3 (complaint submission): the routes of Sprints 1 to 3, so the server needs no RabbitMQ. The in-process AI
pipeline (mode "in-process") and the RabbitMQ mode ("broker") return with the automatic analysis (Sprint 4).
Usage: python launch_core_service.py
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

settings = ApplicationSettings.from_environment()

uvicorn.run(
    create_app(settings, tenant_document_database=in_memory_document_database()),
    host="127.0.0.1", port=CORE_PORT, log_level="warning",
)
