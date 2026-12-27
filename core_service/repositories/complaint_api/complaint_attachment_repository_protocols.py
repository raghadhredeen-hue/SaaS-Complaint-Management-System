"""What the attachments use case needs from storage (DIP); `SqlAlchemyComplaintAttachmentRepository` implements both."""

from typing import Protocol
from uuid import UUID

from core_service.complaint_api.complaint_attachment import ComplaintAttachment
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus


class ComplaintAttachmentReader(Protocol):
    def list_complaint_attachments(self, complaint_id: UUID) -> list[ComplaintAttachment]:
        """Oldest first."""
        ...

    def find_complaint_attachment(self, complaint_id: UUID, complaint_attachment_id: UUID) -> ComplaintAttachment | None:
        ...


class ComplaintAttachmentWriter(Protocol):
    def lock_complaint_for_attachment_change(self, complaint_id: UUID) -> ComplaintStatus:
        """The complaint's status, with the complaint locked until the transaction ends.

        Two files added at the same moment are counted one after the other, so the
        limit holds; and the complaint cannot be closed while a file is added.
        """
        ...

    def count_complaint_attachments(self, complaint_id: UUID) -> int: ...

    def add_complaint_attachment(self, attachment: ComplaintAttachment) -> None: ...

    def remove_complaint_attachment(self, complaint_attachment_id: UUID) -> None: ...
