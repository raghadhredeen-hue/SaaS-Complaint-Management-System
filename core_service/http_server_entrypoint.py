"""Uvicorn target: `uvicorn core_service.http_server_entrypoint:application --host 0.0.0.0 --port 8000`."""

from core_service.application_factory import create_app

application = create_app()
