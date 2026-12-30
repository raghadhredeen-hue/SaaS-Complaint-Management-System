"""In-memory implementations of the internal comment (FR-18) and escalation (FR-39) repositories."""

from dataclasses import replace
from datetime import datetime
from uuid import UUID

from core_service.complaint_lifecycle.complaint_escalation import ComplaintEscalation, ComplaintEscalationFacts
from core_service.complaint_lifecycle.internal_comment import InternalComment
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository


class InMemoryInternalCommentRepository:
    def __init__(self) -> None:
        self.comments: dict[UUID, InternalComment] = {}

    def list_internal_comments(self, complaint_id: UUID) -> list[InternalComment]:
        found = [comment for comment in self.comments.values() if comment.complaint_id == complaint_id]
        return sorted(found, key=lambda comment: comment.written_at)

    def find_internal_comment(self, complaint_id: UUID, internal_comment_id: UUID) -> InternalComment | None:
        comment = self.comments.get(internal_comment_id)
        return comment if comment is not None and comment.complaint_id == complaint_id else None

    def add_internal_comment(self, comment: InternalComment) -> None:
        self.comments[comment.internal_comment_id] = comment

    def revise_internal_comment(self, internal_comment_id: UUID, comment_text: str, edited_at: datetime) -> None:
        self.comments[internal_comment_id] = replace(
            self.comments[internal_comment_id], comment_text=comment_text, edited_at=edited_at
        )

    def delete_internal_comment(self, internal_comment_id: UUID) -> None:
        del self.comments[internal_comment_id]


class InMemoryComplaintEscalationRepository:
    def __init__(self, complaints: InMemoryComplaintRecordRepository) -> None:
        self._complaints = complaints
        self.escalations: list[ComplaintEscalation] = []

    def lock_complaint_for_escalation(self, complaint_id: UUID) -> ComplaintEscalationFacts:
        self._complaints.row_lock_count += 1
        complaint = self._complaints._stored(complaint_id)
        return ComplaintEscalationFacts(complaint.status, complaint.assigned_employee_account_id)

    def add_complaint_escalation(self, escalation: ComplaintEscalation) -> None:
        self.escalations.append(escalation)

    def list_complaint_escalations(self, complaint_id: UUID) -> list[ComplaintEscalation]:
        found = [escalation for escalation in self.escalations if escalation.complaint_id == complaint_id]
        return sorted(found, key=lambda escalation: escalation.escalated_at)
