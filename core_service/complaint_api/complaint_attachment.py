"""A file attached to a complaint (FR-30), independent of any database.

Every party of the complaint may attach files while it is not closed: the
customer who submitted it (also right after submitting), the assigned employee
and the tenant admin. The customer sees only the files the customer attached;
the staff see every file. Only who attached a file can remove it, and not after
the complaint is closed. A complaint has at most `MAXIMUM_COMPLAINT_ATTACHMENTS`
files, of at most `MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES` each.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from core_service.complaint_api.complaint_attachment_file_types import ComplaintAttachmentFileType

MAXIMUM_COMPLAINT_ATTACHMENTS = 5
MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES = 10 * 1024 * 1024
MAXIMUM_COMPLAINT_ATTACHMENT_FILE_NAME_LENGTH = 255


@dataclass(frozen=True, slots=True)
class ComplaintAttachment:
    complaint_attachment_id: UUID
    complaint_id: UUID
    file_name: str  # as the person named it, cleaned (no folders, no control characters)
    file_type: ComplaintAttachmentFileType  # read from the content, not from the name
    size_in_bytes: int
    uploaded_by_account_id: UUID
    uploaded_by_customer: bool  # the customer sees only these
    uploaded_at: datetime

    @property
    def file_key(self) -> str:
        return complaint_attachment_file_key(self.complaint_id, self.complaint_attachment_id)


def complaint_attachment_file_key(complaint_id: UUID, complaint_attachment_id: UUID) -> str:
    """Where the file is in the tenant's storage: built from ids only, never from the file name."""
    return f"complaints/{complaint_id}/{complaint_attachment_id}"
