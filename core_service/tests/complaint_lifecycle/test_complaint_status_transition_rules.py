import pytest

from core_service.complaint_lifecycle.complaint_domain_errors import (
    ComplaintResolutionRequiredForResolvedStatus,
    ComplaintStatusTransitionNotAllowed,
    ComplaintStatusTransitionReasonMissing,
)
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus as Status
from core_service.complaint_lifecycle.complaint_lifecycle_schemas import transition_rule_responses
from core_service.complaint_lifecycle.complaint_status_transition_requirements import ProposedStatusTransition
from core_service.complaint_lifecycle.complaint_status_transition_rules import (
    ALLOWED_COMPLAINT_STATUS_TRANSITIONS,
    ComplaintStatusTransitionPolicy,
)

policy = ComplaintStatusTransitionPolicy()


@pytest.mark.parametrize(
    "proposed",
    [
        ProposedStatusTransition(None, Status.NEW),
        ProposedStatusTransition(Status.NEW, Status.IN_PROGRESS),
        ProposedStatusTransition(Status.NEW, Status.CLOSED, transition_reason="شكوى مكررة"),
        ProposedStatusTransition(Status.IN_PROGRESS, Status.RESOLVED, resolution_summary="استُبدل الجهاز"),
        ProposedStatusTransition(Status.RESOLVED, Status.CLOSED),
        ProposedStatusTransition(Status.RESOLVED, Status.IN_PROGRESS, transition_reason="المشكلة عادت"),
        ProposedStatusTransition(Status.CLOSED, Status.IN_PROGRESS, transition_reason="الزبون أعاد التواصل"),
    ],
)
def test_allowed_transitions_with_their_requirements_met_pass(proposed) -> None:
    policy.ensure_allowed(proposed)


@pytest.mark.parametrize(
    ("previous_status", "new_status"),
    [
        (Status.NEW, Status.RESOLVED),
        (Status.IN_PROGRESS, Status.NEW),
        (Status.IN_PROGRESS, Status.CLOSED),
        (Status.RESOLVED, Status.NEW),
        (Status.CLOSED, Status.RESOLVED),
        (Status.CLOSED, Status.NEW),
        (Status.RESOLVED, Status.RESOLVED),
        (None, Status.IN_PROGRESS),
    ],
)
def test_transitions_outside_the_list_are_refused(previous_status, new_status) -> None:
    with pytest.raises(ComplaintStatusTransitionNotAllowed):
        policy.ensure_allowed(
            ProposedStatusTransition(previous_status, new_status, transition_reason="سبب", resolution_summary="حل")
        )


@pytest.mark.parametrize("reason", [None, "", "   "])
@pytest.mark.parametrize(
    ("previous_status", "new_status"),
    [(Status.RESOLVED, Status.IN_PROGRESS), (Status.CLOSED, Status.IN_PROGRESS), (Status.NEW, Status.CLOSED)],
    ids=["reopen_resolved", "reopen_closed", "close_new"],
)
def test_reopening_and_closing_a_new_complaint_need_a_reason(previous_status, new_status, reason) -> None:
    with pytest.raises(ComplaintStatusTransitionReasonMissing):
        policy.ensure_allowed(ProposedStatusTransition(previous_status, new_status, transition_reason=reason))


def test_resolving_needs_a_resolution_summary() -> None:
    with pytest.raises(ComplaintResolutionRequiredForResolvedStatus):
        policy.ensure_allowed(ProposedStatusTransition(Status.IN_PROGRESS, Status.RESOLVED))


def test_each_status_pair_appears_once_and_every_status_is_reachable() -> None:
    pairs = [(rule.previous_status, rule.new_status) for rule in ALLOWED_COMPLAINT_STATUS_TRANSITIONS]

    assert len(pairs) == len(set(pairs))
    assert {new_status for _, new_status in pairs} == set(Status)


def test_next_statuses_of_a_resolved_complaint_are_closed_or_reopened() -> None:
    next_statuses = {
        rule.new_status for rule in ALLOWED_COMPLAINT_STATUS_TRANSITIONS if rule.previous_status is Status.RESOLVED
    }

    assert next_statuses == {Status.CLOSED, Status.IN_PROGRESS}


def test_rules_sent_to_the_frontend_leave_out_registration_and_name_required_inputs() -> None:
    responses = {(rule.previous_status, rule.new_status): rule.required_inputs for rule in transition_rule_responses(policy)}

    assert (None, Status.NEW) not in responses
    assert responses[(Status.RESOLVED, Status.IN_PROGRESS)] == ["transition_reason"]
    assert responses[(Status.IN_PROGRESS, Status.RESOLVED)] == ["resolution_summary"]
    assert responses[(Status.NEW, Status.IN_PROGRESS)] == []
