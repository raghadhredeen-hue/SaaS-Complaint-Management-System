"""`AiAnalysisSettingsReader` / `AiAnalysisSettingsWriter` and their SQLAlchemy implementation (D15)."""

from typing import Protocol

from sqlalchemy.orm import Session

from core_service.repositories.tenant_setup.ai_analysis_settings_tables import (
    AI_ANALYSIS_SETTINGS_ROW_ID,
    AiAnalysisSettingsRow,
)
from core_service.tenant_setup.ai_analysis_settings import AiAnalysisSettings


class AiAnalysisSettingsReader(Protocol):
    def get_ai_analysis_settings(self) -> AiAnalysisSettings:
        """Provisioning seeds the row, so it always exists."""
        ...


class AiAnalysisSettingsWriter(Protocol):
    def save_ai_analysis_settings(self, settings: AiAnalysisSettings) -> None: ...


class SqlAlchemyAiAnalysisSettingsRepository:
    def __init__(self, tenant_database_session: Session) -> None:
        self._session = tenant_database_session

    def get_ai_analysis_settings(self) -> AiAnalysisSettings:
        row = self._session.get(AiAnalysisSettingsRow, AI_ANALYSIS_SETTINGS_ROW_ID)
        if row is None:
            raise LookupError("The tenant database has no ai_analysis_settings row; provisioning seeds it.")
        return AiAnalysisSettings(row.classification_confidence_threshold)

    def save_ai_analysis_settings(self, settings: AiAnalysisSettings) -> None:
        self._session.merge(
            AiAnalysisSettingsRow(
                ai_analysis_settings_id=AI_ANALYSIS_SETTINGS_ROW_ID,
                classification_confidence_threshold=settings.classification_confidence_threshold,
            )
        )
        self._session.flush()
