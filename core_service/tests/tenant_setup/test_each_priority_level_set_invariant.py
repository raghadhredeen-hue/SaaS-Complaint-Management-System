from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

import pytest

from core_service.tenant_setup.priority_level import PriorityLevel
from core_service.tenant_setup.priority_level_set_validation import (
    ActiveLevelCountInvariant,
    FullUrgencyScoreCoverageInvariant,
    PriorityLevelSetValidator,
    SingleActiveFallbackInvariant,
)
from core_service.tenant_setup.tenant_setup_domain_errors import PriorityLevelSetInvalid


def _level(score: str, *, fallback: bool = False, active: bool = True) -> PriorityLevel:
    return PriorityLevel(uuid4(), "مستوى", "Level", Decimal(score), (), fallback, active)


def test_the_seeded_set_keeps_every_rule(seeded_priority_levels) -> None:
    PriorityLevelSetValidator().ensure_valid(seeded_priority_levels)


@pytest.mark.parametrize("active_count", [1, 6])
def test_active_level_count_outside_two_to_five_is_rejected(active_count: int) -> None:
    levels = [_level(f"0.{index}0") for index in range(active_count)]

    with pytest.raises(PriorityLevelSetInvalid) as raised:
        ActiveLevelCountInvariant().check(levels)
    assert raised.value.reason_code == "active_level_count"


def test_inactive_levels_do_not_count_as_active() -> None:
    levels = [_level("0.50"), _level("0.00"), *(_level("0.90", active=False) for _ in range(5))]

    ActiveLevelCountInvariant().check(levels)


@pytest.mark.parametrize(
    "fallback_flags",
    [(False, False, False), (True, True, False)],
    ids=["no_fallback", "two_fallbacks"],
)
def test_anything_but_one_fallback_is_rejected(fallback_flags) -> None:
    levels = [_level(score, fallback=flag) for score, flag in zip(("0.70", "0.40", "0.00"), fallback_flags)]

    with pytest.raises(PriorityLevelSetInvalid) as raised:
        SingleActiveFallbackInvariant().check(levels)
    assert raised.value.reason_code == "fallback_level_count"


def test_an_inactive_fallback_is_rejected() -> None:
    levels = [_level("0.70"), _level("0.40", fallback=True, active=False), _level("0.00")]

    with pytest.raises(PriorityLevelSetInvalid):
        SingleActiveFallbackInvariant().check(levels)


def test_two_active_levels_with_the_same_threshold_are_rejected() -> None:
    levels = [_level("0.40"), _level("0.40", fallback=True), _level("0.00")]

    with pytest.raises(PriorityLevelSetInvalid) as raised:
        FullUrgencyScoreCoverageInvariant().check(levels)
    assert raised.value.reason_code == "urgency_score_coverage"


def test_least_urgent_level_must_start_at_zero(seeded_priority_levels) -> None:
    without_zero = [
        replace(level, minimum_urgency_score=Decimal("0.10")) if level.minimum_urgency_score == 0 else level
        for level in seeded_priority_levels
    ]

    with pytest.raises(PriorityLevelSetInvalid):
        FullUrgencyScoreCoverageInvariant().check(without_zero)


def test_an_inactive_level_may_share_a_threshold_with_an_active_one(seeded_priority_levels) -> None:
    FullUrgencyScoreCoverageInvariant().check([*seeded_priority_levels, _level("0.40", active=False)])


def test_validator_runs_only_the_invariants_it_is_given(seeded_priority_levels) -> None:
    class AlwaysRefusing:
        reason_code = "always_refusing"

        def check(self, priority_levels) -> None:
            raise PriorityLevelSetInvalid(self.reason_code, "refused")

    with pytest.raises(PriorityLevelSetInvalid) as raised:
        PriorityLevelSetValidator([AlwaysRefusing()]).ensure_valid(seeded_priority_levels)
    assert raised.value.reason_code == "always_refusing"
