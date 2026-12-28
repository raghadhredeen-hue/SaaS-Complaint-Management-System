"""The tenant's AI analysis settings at submission time (FR-36).

Priority rules are not here any more: each rule lives on the priority level it
selects (`PriorityLevelSnapshot.minimum_urgency_score` and `trigger_keywords`,
ADR-016). Keeping them in two places would let them disagree.
"""

from pydantic import BaseModel, ConfigDict, Field


class AiAnalysisSettingsSnapshot(BaseModel):
    model_config = ConfigDict(frozen=True)

    classification_confidence_threshold: float = Field(ge=0.0, le=1.0)
