"""Storage of internal comments (FR-18): the Protocols the use case needs (DIP), and their SQLAlchemy implementation."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from core_service.complaint_lifecycle.internal_comment import InternalComment
from core_service.repositories.complaint_lifecycle.internal_comment_tables import ComplaintInternalCommentRow


class InternalCommentReader(Protocol):
    def list_internal_comments(self, complaint_id: UUID) -> list[InternalComment]:
        """Oldest first."""
        ...

    def find_internal_comment(self, complaint_id: UUID, internal_comment_id: UUID) -> InternalComment | None: ...


class InternalCommentWriter(Protocol):
    def add_internal_comment(self, comment: InternalComment) -> None: ...

    def revise_internal_comment(self, internal_comment_id: UUID, comment_text: str, edited_at: datetime) -> None: ...

    def delete_internal_comment(self, internal_comment_id: UUID) -> None: ...


class SqlAlchemyInternalCommentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_internal_comments(self, complaint_id: UUID) -> list[InternalComment]:
        rows = self._session.scalars(
            select(ComplaintInternalCommentRow)
            .where(ComplaintInternalCommentRow.complaint_id == complaint_id)
            .order_by(ComplaintInternalCommentRow.written_at, ComplaintInternalCommentRow.internal_comment_id)
        )
        return [_comment_of(row) for row in rows]

    def find_internal_comment(self, complaint_id: UUID, internal_comment_id: UUID) -> InternalComment | None:
        row = self._session.scalar(
            select(ComplaintInternalCommentRow).where(
                ComplaintInternalCommentRow.complaint_id == complaint_id,
                ComplaintInternalCommentRow.internal_comment_id == internal_comment_id,
            )
        )
        return _comment_of(row) if row else None

    def add_internal_comment(self, comment: InternalComment) -> None:
        self._session.add(ComplaintInternalCommentRow(
            internal_comment_id=comment.internal_comment_id,
            complaint_id=comment.complaint_id,
            written_by_account_id=comment.written_by_account_id,
            comment_text=comment.comment_text,
            written_at=comment.written_at,
        ))
        self._session.flush()

    def revise_internal_comment(self, internal_comment_id: UUID, comment_text: str, edited_at: datetime) -> None:
        self._session.execute(
            update(ComplaintInternalCommentRow)
            .where(ComplaintInternalCommentRow.internal_comment_id == internal_comment_id)
            .values(comment_text=comment_text, edited_at=edited_at)
        )

    def delete_internal_comment(self, internal_comment_id: UUID) -> None:
        self._session.execute(
            delete(ComplaintInternalCommentRow).where(ComplaintInternalCommentRow.internal_comment_id == internal_comment_id)
        )


def _comment_of(row: ComplaintInternalCommentRow) -> InternalComment:
    return InternalComment(
        internal_comment_id=row.internal_comment_id,
        complaint_id=row.complaint_id,
        written_by_account_id=row.written_by_account_id,
        comment_text=row.comment_text,
        written_at=row.written_at,
        edited_at=row.edited_at,
    )
