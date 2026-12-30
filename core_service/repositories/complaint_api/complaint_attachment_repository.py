"""`SqlAlchemyComplaintAttachmentRepository`: `complaint_attachments` in the tenant database (FR-30)."""

from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from core_service.complaint_api.complaint_attachment import ComplaintAttachment
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.repositories.complaint_api.complaint_attachment_tables import ComplaintAttachmentRow
from core_service.repositories.complaint_lifecycle.complaint_tables import ComplaintRow


class SqlAlchemyComplaintAttachmentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def lock_complaint_for_attachment_change(self, complaint_id: UUID) -> ComplaintStatus:
        return self._session.execute(
            select(ComplaintRow.status).where(ComplaintRow.complaint_id == complaint_id).with_for_update()
        ).scalar_one()

    def count_complaint_attachments(self, complaint_id: UUID) -> int:
        return self._session.execute(
            select(func.count()).select_from(ComplaintAttachmentRow).where(ComplaintAttachmentRow.complaint_id == complaint_id)
        ).scalar_one()

    def add_complaint_attachment(self, attachment: ComplaintAttachment) -> None:
        self._session.add(ComplaintAttachmentRow(
            complaint_attachment_id=attachment.complaint_attachment_id,
            complaint_id=attachment.complaint_id,
            file_name=attachment.file_name,
            file_type=attachment.file_type,
            size_in_bytes=attachment.size_in_bytes,
            uploaded_by_account_id=attachment.uploaded_by_account_id,
            uploaded_by_customer=attachment.uploaded_by_customer,
            uploaded_at=attachment.uploaded_at,
        ))
        self._session.flush()

    def remove_complaint_attachment(self, complaint_attachment_id: UUID) -> None:
        self._session.execute(
            delete(ComplaintAttachmentRow).where(ComplaintAttachmentRow.complaint_attachment_id == complaint_attachment_id)
        )

    def list_complaint_attachments(self, complaint_id: UUID) -> list[ComplaintAttachment]:
        rows = self._session.execute(
            select(ComplaintAttachmentRow)
            .where(ComplaintAttachmentRow.complaint_id == complaint_id)
            .order_by(ComplaintAttachmentRow.uploaded_at, ComplaintAttachmentRow.complaint_attachment_id)
        ).scalars()
        return [_attachment_of(row) for row in rows]

    def find_complaint_attachment(self, complaint_id: UUID, complaint_attachment_id: UUID) -> ComplaintAttachment | None:
        row = self._session.execute(
            select(ComplaintAttachmentRow).where(
                ComplaintAttachmentRow.complaint_id == complaint_id,
                ComplaintAttachmentRow.complaint_attachment_id == complaint_attachment_id,
            )
        ).scalar_one_or_none()
        return _attachment_of(row) if row else None


def _attachment_of(row: ComplaintAttachmentRow) -> ComplaintAttachment:
    return ComplaintAttachment(
        complaint_attachment_id=row.complaint_attachment_id,
        complaint_id=row.complaint_id,
        file_name=row.file_name,
        file_type=row.file_type,
        size_in_bytes=row.size_in_bytes,
        uploaded_by_account_id=row.uploaded_by_account_id,
        uploaded_by_customer=row.uploaded_by_customer,
        uploaded_at=row.uploaded_at,
    )
