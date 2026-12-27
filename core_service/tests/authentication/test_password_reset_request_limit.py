"""The limit on reset links to one address (FR-27): two links, two minutes apart, then 24 hours after the last."""

from datetime import UTC, datetime, timedelta

from core_service.authentication.password_reset_request_limit import allowance_after

T = datetime(2026, 11, 19, 20, 0, tzinfo=UTC)


def test_no_request_yet_allows_one_now() -> None:
    assert allowance_after([]) is None


def test_after_the_first_link_one_more_after_two_minutes() -> None:
    allowance = allowance_after([T])

    assert (allowance.next_request_allowed_at, allowance.links_left) == (T + timedelta(minutes=2), 1)


def test_after_the_second_link_the_next_waits_24_hours_after_it() -> None:
    allowance = allowance_after([T + timedelta(minutes=5), T])

    assert (allowance.next_request_allowed_at, allowance.links_left) == (T + timedelta(minutes=5, hours=24), 0)


def test_two_links_more_than_24_hours_apart_are_not_a_pair() -> None:
    allowance = allowance_after([T + timedelta(hours=25), T])

    assert (allowance.next_request_allowed_at, allowance.links_left) == (T + timedelta(hours=25, minutes=2), 1)
