"""An internal comment: a note the staff of a complaint write for each other (FR-18), independent of any database.

The customer never sees one, through any route: "internal" is in its name so that no
response type shows it by mistake. A customer's own message would be a separate kind.
Its author may change or delete it during `INTERNAL_COMMENT_CHANGE_WINDOW` after
writing it; after that it stays as written. Every change is in the audit log.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

MAXIMUM_INTERNAL_COMMENT_LENGTH = 2000  # the request DTO and the column both use this value
INTERNAL_COMMENT_CHANGE_WINDOW = timedelta(minutes=15)


@dataclass(frozen=True, slots=True)
class InternalComment:
    internal_comment_id: UUID
    complaint_id: UUID
    written_by_account_id: UUID
    comment_text: str
    written_at: datetime
    edited_at: datetime | None = None

    def change_window_ends_at(self) -> datetime:
        return self.written_at + INTERNAL_COMMENT_CHANGE_WINDOW
