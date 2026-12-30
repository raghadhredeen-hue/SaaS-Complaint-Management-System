"""`InternalCommentPosting`: write, change, delete and read a complaint's internal comments (FR-18).

The route has already checked that the account is staff, sees the complaint, and (to
write) holds `complaint_internal_comments.write`. Here: only the author changes or
deletes a comment, and only within `INTERNAL_COMMENT_CHANGE_WINDOW`. Each change
dispatches its event; the audit log records it in the same transaction.
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from core_service.complaint_lifecycle.complaint_domain_errors import (
    InternalCommentChangeNotAllowed,
    InternalCommentChangeWindowClosed,
    InternalCommentNotFound,
)
from core_service.complaint_lifecycle.complaint_domain_events import (
    InternalCommentDeleted,
    InternalCommentPosted,
    InternalCommentRevised,
)
from core_service.complaint_lifecycle.internal_comment import INTERNAL_COMMENT_CHANGE_WINDOW, InternalComment
from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.complaint_lifecycle.internal_comment_repository import (
    InternalCommentReader,
    InternalCommentWriter,
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


class InternalCommentPosting:
    def __init__(
        self,
        internal_comment_reader: InternalCommentReader,
        internal_comment_writer: InternalCommentWriter,
        domain_event_dispatcher: DomainEventDispatcher,
        current_time: Callable[[], datetime] = _utc_now,
        new_comment_id: Callable[[], UUID] = uuid4,
    ) -> None:
        self._reader = internal_comment_reader
        self._writer = internal_comment_writer
        self._dispatcher = domain_event_dispatcher
        self._current_time = current_time
        self._new_comment_id = new_comment_id

    def list_internal_comments(self, complaint_id: UUID) -> list[InternalComment]:
        return self._reader.list_internal_comments(complaint_id)

    def post_internal_comment(self, complaint_id: UUID, written_by_account_id: UUID, comment_text: str) -> InternalComment:
        comment = InternalComment(
            internal_comment_id=self._new_comment_id(),
            complaint_id=complaint_id,
            written_by_account_id=written_by_account_id,
            comment_text=comment_text,
            written_at=self._current_time(),
        )
        self._writer.add_internal_comment(comment)
        self._dispatcher.dispatch(InternalCommentPosted(complaint_id, comment.internal_comment_id, written_by_account_id))
        return comment

    def revise_internal_comment(
        self, complaint_id: UUID, internal_comment_id: UUID, revised_by_account_id: UUID, comment_text: str
    ) -> InternalComment:
        comment = self._changeable_comment(complaint_id, internal_comment_id, revised_by_account_id)
        edited_at = self._current_time()
        self._writer.revise_internal_comment(internal_comment_id, comment_text, edited_at)
        self._dispatcher.dispatch(InternalCommentRevised(
            complaint_id, internal_comment_id, revised_by_account_id, comment.comment_text
        ))
        return replace(comment, comment_text=comment_text, edited_at=edited_at)

    def delete_internal_comment(self, complaint_id: UUID, internal_comment_id: UUID, deleted_by_account_id: UUID) -> None:
        comment = self._changeable_comment(complaint_id, internal_comment_id, deleted_by_account_id)
        self._writer.delete_internal_comment(internal_comment_id)
        self._dispatcher.dispatch(InternalCommentDeleted(
            complaint_id, internal_comment_id, deleted_by_account_id, comment.comment_text
        ))

    def _changeable_comment(self, complaint_id: UUID, internal_comment_id: UUID, account_id: UUID) -> InternalComment:
        comment = self._reader.find_internal_comment(complaint_id, internal_comment_id)
        if comment is None:
            raise InternalCommentNotFound(internal_comment_id)
        if comment.written_by_account_id != account_id:
            raise InternalCommentChangeNotAllowed(internal_comment_id)
        if self._current_time() > comment.change_window_ends_at():
            raise InternalCommentChangeWindowClosed(
                internal_comment_id, int(INTERNAL_COMMENT_CHANGE_WINDOW.total_seconds() // 60)
            )
        return comment
