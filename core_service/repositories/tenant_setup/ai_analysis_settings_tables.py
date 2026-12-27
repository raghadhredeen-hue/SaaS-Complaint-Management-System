"""SQLAlchemy mapping of `ai_analysis_settings` (migration 0005): one row per tenant database."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, Numeric, SmallInteger, func
from sqlalchemy.orm import Mapped, mapped_column

from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable

AI_ANALYSIS_SETTINGS_ROW_ID = 1


class AiAnalysisSettingsRow(TenantDatabaseTable):
    __tablename__ = "ai_analysis_settings"
    __table_args__ = (
        CheckConstraint(f"ai_analysis_settings_id = {AI_ANALYSIS_SETTINGS_ROW_ID}", name="ai_analysis_settings_single_row"),
    )

    ai_analysis_settings_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    classification_confidence_threshold: Mapped[Decimal] = mapped_column(Numeric(3, 2))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
