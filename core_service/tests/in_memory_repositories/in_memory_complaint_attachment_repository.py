"""In-memory attachments (FR-30) and an in-memory tenant file storage, for tests without PostgreSQL or a disk."""

import io
from uuid import UUID

from core_service.complaint_api.complaint_attachment import ComplaintAttachment
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileNotFound
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository


class InMemoryComplaintAttachmentRepository:
    def __init__(self, complaints: InMemoryComplaintRecordRepository) -> None:
        self._complaints = complaints
        self.attachments: dict[UUID, ComplaintAttachment] = {}
        self.complaint_lock_count = 0

    def lock_complaint_for_attachment_change(self, complaint_id: UUID) -> ComplaintStatus:
        self.complaint_lock_count += 1
        return self._complaints.complaints[complaint_id].status

    def count_complaint_attachments(self, complaint_id: UUID) -> int:
        return sum(1 for attachment in self.attachments.values() if attachment.complaint_id == complaint_id)

    def add_complaint_attachment(self, attachment: ComplaintAttachment) -> None:
        self.attachments[attachment.complaint_attachment_id] = attachment

    def remove_complaint_attachment(self, complaint_attachment_id: UUID) -> None:
        del self.attachments[complaint_attachment_id]

    def list_complaint_attachments(self, complaint_id: UUID) -> list[ComplaintAttachment]:
        return sorted(
            (attachment for attachment in self.attachments.values() if attachment.complaint_id == complaint_id),
            key=lambda attachment: attachment.uploaded_at,
        )

    def find_complaint_attachment(self, complaint_id: UUID, complaint_attachment_id: UUID) -> ComplaintAttachment | None:
        attachment = self.attachments.get(complaint_attachment_id)
        return attachment if attachment and attachment.complaint_id == complaint_id else None


class InMemoryTenantFileStorage:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    def save_file(self, file_key: str, content: bytes) -> None:
        self.files[file_key] = content

    def open_file(self, file_key: str):
        if file_key not in self.files:
            raise TenantFileNotFound(file_key)
        return io.BytesIO(self.files[file_key])

    def delete_file(self, file_key: str) -> None:
        self.files.pop(file_key, None)
