"""`OverdueAnalysisRecovery`: complaints whose analysis never came back still get handled (FR-13, R9).

When `ComplaintCreated` was lost (broker down) or the AI Microservice is
unavailable, a complaint would wait forever. After `overdue_after`, it gets the
tenant's fallback priority level with a review flag, and goes to manual
department review. A result that arrives later is still applied, unless a
person has chosen in the meantime.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.complaint_lifecycle.complaint_priority_assignment import ComplaintPriorityAssignment
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintAwaitingAnalysisReader,
)

DEFAULT_OVERDUE_ANALYSIS_AFTER = timedelta(minutes=10)


class OverdueAnalysisRecovery:
    def __init__(
        self,
        complaint_awaiting_analysis_reader: ComplaintAwaitingAnalysisReader,
        complaint_department_routing: ComplaintDepartmentRouting,
        complaint_priority_assignment: ComplaintPriorityAssignment,
        current_time: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._reader = complaint_awaiting_analysis_reader
        self._complaint_department_routing = complaint_department_routing
        self._complaint_priority_assignment = complaint_priority_assignment
        self._current_time = current_time

    def recover_overdue_complaints(self, overdue_after: timedelta = DEFAULT_OVERDUE_ANALYSIS_AFTER) -> int:
        overdue_complaint_ids = self._reader.list_complaint_ids_awaiting_analysis(self._current_time() - overdue_after)
        for complaint_id in overdue_complaint_ids:
            self._complaint_priority_assignment.assign_fallback_for_overdue_analysis(complaint_id)
            self._complaint_department_routing.mark_unclassified_for_overdue_analysis(complaint_id)
        return len(overdue_complaint_ids)
