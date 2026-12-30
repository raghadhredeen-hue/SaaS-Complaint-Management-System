"""`UrgencyScoreThresholdPriorityRule`: the most urgent level whose minimum the score reaches (ADR-016).

Core Service guarantees the active levels cover every score from 0 to 1, so
when a score exists this rule always finds a level. Without a score it does
not apply.
"""

from uuid import UUID

from ai_microservice.priority_assessment.priority_level_selection_rule_protocol import PriorityAssessmentInput


class UrgencyScoreThresholdPriorityRule:
    def select_priority_level(self, assessment_input: PriorityAssessmentInput) -> UUID | None:
        if assessment_input.urgency_score is None:
            return None
        for level in assessment_input.levels_most_urgent_first():
            if assessment_input.urgency_score >= level.minimum_urgency_score:
                return level.priority_level_id
        return None
