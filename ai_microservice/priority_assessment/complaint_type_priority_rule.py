"""`ComplaintTypePriorityRule`: the complaint type the customer chose sets its level (D17).

The tenant admin gives each complaint type one of the tenant's priority levels;
Core Service sends the level of the chosen type in the snapshot. The rule comes
after the tenant keywords and before the urgency score. A type level that is no
longer an active level of the tenant (not in the snapshot) is ignored, so the
next rule decides. Without a type the rule does not apply.
"""

from uuid import UUID

from ai_microservice.priority_assessment.priority_level_selection_rule_protocol import PriorityAssessmentInput


class ComplaintTypePriorityRule:
    def select_priority_level(self, assessment_input: PriorityAssessmentInput) -> UUID | None:
        type_level_id = assessment_input.complaint_type_priority_level_id
        if type_level_id is None:
            return None
        active_level_ids = {level.priority_level_id for level in assessment_input.tenant_priority_levels}
        return type_level_id if type_level_id in active_level_ids else None
