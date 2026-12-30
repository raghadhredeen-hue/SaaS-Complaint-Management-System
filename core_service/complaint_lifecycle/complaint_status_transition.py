"""One recorded change of a complaint's status (ADR-015), independent of any database.

The SQLAlchemy mapping is `ComplaintStatusTransitionRow`; only the repository
converts between the two.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus

MAXIMUM_TRANSITION_REASON_LENGTH = 1000  # the request DTO and the database CHECK both use this value


@dataclass(frozen=True, slots=True)
class ComplaintStatusTransition:
    complaint_status_transition_id: UUID
    complaint_id: UUID
    previous_status: ComplaintStatus | None  # None only for the registration row
    new_status: ComplaintStatus
    changed_by_account_id: UUID
    changed_at: datetime
    transition_reason: str | None
