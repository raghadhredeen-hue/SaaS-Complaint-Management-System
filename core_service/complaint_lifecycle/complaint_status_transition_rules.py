"""The only list of allowed status transitions and what each one requires (FR-15, FR-16, FR-19, FR-29, ADR-015).

The four statuses do not overlap. Reopening is the transition from `resolved` or
`closed` back to `in_progress`, with a reason. A new transition is one line in
`ALLOWED_COMPLAINT_STATUS_TRANSITIONS` (OCP). The frontend reads this list from
`GET /complaint-status-transition-rules` and never copies it.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintStatusTransitionNotAllowed
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_status_transition_requirements import (
    ProposedStatusTransition,
    ResolutionSummaryRequirement,
    StatusTransitionRequirement,
    TransitionReasonRequirement,
)


@dataclass(frozen=True, slots=True)
class ComplaintStatusTransitionRule:
    previous_status: ComplaintStatus | None  # None: the complaint is being registered
    new_status: ComplaintStatus
    requirements: tuple[StatusTransitionRequirement, ...] = ()


_REASON = TransitionReasonRequirement()
_RESOLUTION_SUMMARY = ResolutionSummaryRequirement()

ALLOWED_COMPLAINT_STATUS_TRANSITIONS: tuple[ComplaintStatusTransitionRule, ...] = (
    ComplaintStatusTransitionRule(None, ComplaintStatus.NEW),                                         # FR-10 registration
    ComplaintStatusTransitionRule(ComplaintStatus.NEW, ComplaintStatus.IN_PROGRESS),
    ComplaintStatusTransitionRule(ComplaintStatus.NEW, ComplaintStatus.CLOSED, (_REASON,)),            # duplicate / out of scope
    ComplaintStatusTransitionRule(ComplaintStatus.IN_PROGRESS, ComplaintStatus.RESOLVED, (_RESOLUTION_SUMMARY,)),  # FR-19
    ComplaintStatusTransitionRule(ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED),
    ComplaintStatusTransitionRule(ComplaintStatus.RESOLVED, ComplaintStatus.IN_PROGRESS, (_REASON,)),  # FR-29 reopen
    ComplaintStatusTransitionRule(ComplaintStatus.CLOSED, ComplaintStatus.IN_PROGRESS, (_REASON,)),    # FR-29 reopen
)


class ComplaintStatusTransitionPolicy:
    """Decides whether a transition may happen. It never writes anything (SRP)."""

    def __init__(
        self, allowed_transitions: Sequence[ComplaintStatusTransitionRule] = ALLOWED_COMPLAINT_STATUS_TRANSITIONS
    ) -> None:
        self._allowed_transitions = tuple(allowed_transitions)
        self._rule_by_status_pair = {
            (rule.previous_status, rule.new_status): rule for rule in self._allowed_transitions
        }

    def ensure_allowed(self, proposed_transition: ProposedStatusTransition) -> None:
        rule = self._rule_by_status_pair.get((proposed_transition.previous_status, proposed_transition.new_status))
        if rule is None:
            raise ComplaintStatusTransitionNotAllowed(
                proposed_transition.previous_status, proposed_transition.new_status
            )
        for requirement in rule.requirements:
            requirement.ensure_satisfied(proposed_transition)

    def transitions_open_to_staff(self) -> list[ComplaintStatusTransitionRule]:
        """Every transition except registration, which only complaint submission records."""
        return [rule for rule in self._allowed_transitions if rule.previous_status is not None]
