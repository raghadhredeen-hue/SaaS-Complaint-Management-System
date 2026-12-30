"""`AIAnalysisCompleted`: published once per complaint by the AI Microservice (ADR-008).

`priority_level_id` is one of the tenant's own levels that arrived in the
snapshot (ADR-016). When assessment failed, it is the tenant's fallback level
and `priority_assessment_failed` is true, so Core Service flags it for review.

The text embedding (FR-35, ADR-012) is an optional field: Core Service stores it in the tenant's
database to find similar complaints, and compares only embeddings of the same encoder
(`complaint_text_embedding_encoder`). Without it (an older AI Microservice, or the embedding
step failed) the result still applies. The extracted details (FR-40) are added the same way, as an
optional field, which keeps each change additive (ADR-014): dates, amounts and numbers found in the
title and description by fixed rules, each as the customer wrote it, in order of appearance. `None`
means the step did not run (an older AI Microservice, or it failed); an empty list means nothing was found.
"""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

AI_ANALYSIS_COMPLETED_SCHEMA_VERSION = 1

ExtractedComplaintDetailKind = Literal["date", "amount", "number"]


class ExtractedComplaintDetail(BaseModel):
    model_config = ConfigDict(frozen=True)

    detail_kind: ExtractedComplaintDetailKind
    detail_text: str = Field(min_length=1)


class AIAnalysisCompleted(BaseModel):
    model_config = ConfigDict(frozen=True)

    schema_version: int = AI_ANALYSIS_COMPLETED_SCHEMA_VERSION
    tenant_id: UUID
    complaint_id: UUID

    suggested_department_id: UUID | None = None
    classification_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    is_unclassified: bool

    priority_level_id: UUID
    priority_assessment_failed: bool

    sentiment_intensity: float | None = Field(default=None, ge=0.0, le=1.0)
    classifier_model_version: str | None = None

    complaint_text_embedding: list[float] | None = None
    complaint_text_embedding_encoder: str | None = None

    extracted_complaint_details: list[ExtractedComplaintDetail] | None = None
