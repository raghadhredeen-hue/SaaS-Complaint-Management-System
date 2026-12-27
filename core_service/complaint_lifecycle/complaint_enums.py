"""The fixed values of a complaint. One enum per concept, no overlap.

- `ComplaintStatus`: the four lifecycle statuses of FR-15. Reopening is a
  transition, not a status (ADR-015).
- `DepartmentRoutingState`: where the department came from. "Unclassified" is
  a routing state; the complaint stays `new`.
- `PriorityAssignmentState`: where the priority level came from (ADR-016).
"""

from enum import StrEnum


class ComplaintStatus(StrEnum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class DepartmentRoutingState(StrEnum):
    AWAITING_ANALYSIS = "awaiting_analysis"
    ROUTED_BY_AI = "routed_by_ai"
    UNCLASSIFIED_NEEDS_REVIEW = "unclassified_needs_review"
    ROUTED_MANUALLY = "routed_manually"


class PriorityAssignmentState(StrEnum):
    AWAITING_ANALYSIS = "awaiting_analysis"
    ASSIGNED_BY_AI = "assigned_by_ai"
    DEFAULTED_NEEDS_REVIEW = "defaulted_needs_review"
    ASSIGNED_MANUALLY = "assigned_manually"
