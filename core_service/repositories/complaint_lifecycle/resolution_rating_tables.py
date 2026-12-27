"""SQLAlchemy mapping of `complaint_resolution_ratings` (migration 0019, FR-32), and its repository.

`resolved_transition_id` is unique: each resolution (its `→ resolved` transition) is rated once.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, SmallInteger, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from core_service.complaint_lifecycle.resolution_rating import (
    MAXIMUM_RATING_COMMENT_LENGTH,
    MAXIMUM_RESOLUTION_RATING,
    MINIMUM_RESOLUTION_RATING,
)
from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable


class ComplaintResolutionRatingRow(TenantDatabaseTable):
    __tablename__ = "complaint_resolution_ratings"
    __table_args__ = (
        CheckConstraint(
            f"resolution_rating BETWEEN {MINIMUM_RESOLUTION_RATING} AND {MAXIMUM_RESOLUTION_RATING}",
            name="complaint_resolution_ratings_rating_in_range",
        ),
        Index("complaint_resolution_ratings_by_complaint", "complaint_id", "rated_at"),
    )

    resolution_rating_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    complaint_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("complaints.complaint_id", ondelete="RESTRICT"))
    resolved_transition_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("complaint_status_transitions.complaint_status_transition_id", ondelete="RESTRICT"),
        unique=True,
    )
    rated_by_account_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("user_accounts.user_account_id", ondelete="RESTRICT")
    )
    resolution_rating: Mapped[int] = mapped_column(SmallInteger)
    rating_comment: Mapped[str | None] = mapped_column(String(MAXIMUM_RATING_COMMENT_LENGTH))
    rated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
