"""The Core Service for the live checks, on 127.0.0.1:8000.

Sprint 2 (platform administration and tenant setup): the routes of Sprints 1 and 2, so the server needs neither
RabbitMQ nor MongoDB. The in-process AI pipeline (mode "in-process"), the RabbitMQ mode ("broker") and the forms' MongoDB in memory
(mongomock) return with their sprints (3 and 4).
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

settings = ApplicationSettings.from_environment()

uvicorn.run(create_app(settings), host="127.0.0.1", port=CORE_PORT, log_level="warning")
