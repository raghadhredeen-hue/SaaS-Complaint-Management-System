"""`AiAnalysisSettingsEditor`: the tenant admin changes the classification confidence threshold (FR-36).

A new threshold applies to complaints submitted from now on; complaints already
analysed keep the threshold of their snapshot (ADR-009).
"""

from decimal import Decimal

from core_service.repositories.tenant_setup.ai_analysis_settings_repository import AiAnalysisSettingsWriter
from core_service.tenant_setup.ai_analysis_settings import AiAnalysisSettings


class AiAnalysisSettingsEditor:
    def __init__(self, ai_analysis_settings_writer: AiAnalysisSettingsWriter) -> None:
        self._ai_analysis_settings_writer = ai_analysis_settings_writer

    def revise_ai_analysis_settings(self, classification_confidence_threshold: Decimal) -> AiAnalysisSettings:
        settings = AiAnalysisSettings(classification_confidence_threshold)
        self._ai_analysis_settings_writer.save_ai_analysis_settings(settings)
        return settings
