"""Scheduled job: gives the fallback priority and manual review to complaints whose analysis is overdue (FR-13).

Run every few minutes (cron): `python -m core_service.overdue_analysis_recovery_entrypoint [--minutes 10]`.
Each tenant is handled in its own unit of work; a failure in one tenant does not stop the others.
"""

import argparse
import logging
from datetime import timedelta

from core_service.application_settings import ApplicationSettings
from core_service.background_process_runtime import BackgroundProcessRuntime
from core_service.event_publisher_consumer.event_publisher_consumer_dependencies import overdue_analysis_recovery_for

logger = logging.getLogger(__name__)


def recover_overdue_complaints_of_every_tenant(runtime: BackgroundProcessRuntime, overdue_after: timedelta) -> dict[str, int]:
    recovered_by_tenant: dict[str, int] = {}
    for tenant in runtime.active_tenants():
        try:
            with runtime.unit_of_work_for(tenant) as unit:
                recovered_by_tenant[tenant.tenant_slug] = overdue_analysis_recovery_for(
                    unit.session, unit.domain_event_dispatcher
                ).recover_overdue_complaints(overdue_after)
        except Exception:
            logger.exception("Overdue analysis recovery failed for tenant %s.", tenant.tenant_slug)
    return recovered_by_tenant


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minutes", type=int, default=10, help="analysis older than this is overdue")
    arguments = parser.parse_args()
    runtime = BackgroundProcessRuntime.from_settings(ApplicationSettings.from_environment())
    for tenant_slug, count in recover_overdue_complaints_of_every_tenant(runtime, timedelta(minutes=arguments.minutes)).items():
        logger.info("%s: %d overdue complaint(s) recovered.", tenant_slug, count)


if __name__ == "__main__":
    main()
