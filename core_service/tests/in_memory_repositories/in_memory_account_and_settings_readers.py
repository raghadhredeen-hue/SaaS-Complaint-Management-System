"""Small in-memory readers for use-case tests: account display names and AI analysis settings."""

from collections.abc import Iterable
from decimal import Decimal
from uuid import UUID

from core_service.tenant_setup.ai_analysis_settings import (
    DEFAULT_CLASSIFICATION_CONFIDENCE_THRESHOLD,
    AiAnalysisSettings,
)


class InMemoryAccountDisplayNameReader:
    def __init__(self, display_names: dict[UUID, str] | None = None) -> None:
        self.display_names = display_names or {}
        self.read_count = 0

    def display_names_of(self, user_account_ids: Iterable[UUID]) -> dict[UUID, str]:
        self.read_count += 1
        return {account_id: self.display_names[account_id] for account_id in user_account_ids if account_id in self.display_names}


class InMemoryAiAnalysisSettingsRepository:
    def __init__(self, threshold: Decimal = DEFAULT_CLASSIFICATION_CONFIDENCE_THRESHOLD) -> None:
        self.settings = AiAnalysisSettings(threshold)

    def get_ai_analysis_settings(self) -> AiAnalysisSettings:
        return self.settings

    def save_ai_analysis_settings(self, settings: AiAnalysisSettings) -> None:
        self.settings = settings
