"""One active priority level of a tenant, as the AI Microservice needs it (ADR-016).

The level itself lives in the tenant database (`priority_levels`). This snapshot
travels inside `ComplaintAnalysisContext`, so the AI Microservice never reads a
database. Names are left out on purpose: the decision uses rank, score and
keywords only, and the names are shown by Core Service and the frontend.
"""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PriorityLevelSnapshot(BaseModel):
    model_config = ConfigDict(frozen=True)

    priority_level_id: UUID
    urgency_rank: int = Field(ge=1, description="1 is the most urgent level of the tenant.")
    minimum_urgency_score: float = Field(ge=0.0, le=1.0)
    trigger_keywords: tuple[str, ...] = ()
    is_fallback_when_assessment_fails: bool = False
