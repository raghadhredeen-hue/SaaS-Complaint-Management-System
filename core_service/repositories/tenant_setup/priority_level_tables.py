"""SQLAlchemy mapping of `priority_levels` (migration 0003). Only the repository uses it.

Two exclusion constraints back the rules of the set in the database, in case two
requests race. They are DEFERRABLE, so one save can move the fallback flag or
swap thresholds between levels; they are checked at commit.
"""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, Numeric, String, Text, Uuid, false, func, text, true
from sqlalchemy.dialects.postgresql import ARRAY, ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column

from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable
from core_service.tenant_setup.priority_level import MAXIMUM_PRIORITY_LEVEL_NAME_LENGTH


class PriorityLevelRow(TenantDatabaseTable):
    __tablename__ = "priority_levels"
    __table_args__ = (
        CheckConstraint(
            "minimum_urgency_score >= 0 AND minimum_urgency_score <= 1",
            name="priority_levels_minimum_urgency_score_range",
        ),
        CheckConstraint(
            "is_active OR NOT is_fallback_when_assessment_fails",
            name="priority_levels_fallback_is_active",
        ),
        ExcludeConstraint(
            ("minimum_urgency_score", "="),
            using="btree",
            where=text("is_active"),
            name="priority_levels_distinct_active_minimum_urgency_score",
            deferrable=True,
            initially="IMMEDIATE",
        ),
        ExcludeConstraint(
            ("is_fallback_when_assessment_fails", "="),
            using="btree",
            where=text("is_fallback_when_assessment_fails"),
            name="priority_levels_single_fallback",
            deferrable=True,
            initially="IMMEDIATE",
        ),
    )

    priority_level_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(MAXIMUM_PRIORITY_LEVEL_NAME_LENGTH))
    name_en: Mapped[str] = mapped_column(String(MAXIMUM_PRIORITY_LEVEL_NAME_LENGTH))
    minimum_urgency_score: Mapped[Decimal] = mapped_column(Numeric(3, 2))
    trigger_keywords: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'"))
    is_fallback_when_assessment_fails: Mapped[bool] = mapped_column(Boolean, server_default=false())
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    due_within_days: Mapped[int | None] = mapped_column(Integer)  # migration 0018, FR-34
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
