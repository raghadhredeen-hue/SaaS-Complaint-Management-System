"""`ComplaintResolution`: a complaint becomes resolved only together with its documented resolution (FR-19).

It asks the recorder for the `in_progress → resolved` transition, passing the
summary so `ResolutionSummaryRequirement` can check it, and stores the summary
once the transition is accepted. It repeats no transition rule (DRY). Both
writes are in the same transaction, so neither is kept without the other.
"""

from uuid import UUID

from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_status_transition import ComplaintStatusTransition
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintResolutionSummaryWriter,
)


class ComplaintResolution:
    def __init__(
        self,
        complaint_resolution_summary_writer: ComplaintResolutionSummaryWriter,
        complaint_status_transition_recorder: ComplaintStatusTransitionRecorder,
    ) -> None:
        self._complaint_resolution_summary_writer = complaint_resolution_summary_writer
        self._complaint_status_transition_recorder = complaint_status_transition_recorder

    def resolve_complaint(
        self, complaint_id: UUID, resolution_summary: str, resolved_by_account_id: UUID
    ) -> ComplaintStatusTransition:
        cleaned_summary = resolution_summary.strip()
        transition = self._complaint_status_transition_recorder.record_transition(
            complaint_id,
            ComplaintStatus.RESOLVED,
            resolved_by_account_id,
            resolution_summary=cleaned_summary,
        )
        self._complaint_resolution_summary_writer.record_resolution_summary(complaint_id, cleaned_summary)
        return transition
