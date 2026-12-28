"""The tenant's AI analysis settings (FR-36), independent of any database.

Priority rules are not here: each rule lives on the priority level it selects
(ADR-016). The default is seeded when the tenant database is provisioned.
"""

from dataclasses import dataclass
from decimal import Decimal

DEFAULT_CLASSIFICATION_CONFIDENCE_THRESHOLD = Decimal("0.60")


@dataclass(frozen=True, slots=True)
class AiAnalysisSettings:
    classification_confidence_threshold: Decimal
