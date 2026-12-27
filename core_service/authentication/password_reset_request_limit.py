"""How often a password reset link may be emailed to one address (FR-27).

- At most `MAXIMUM_LINKS_IN_A_ROW` links: the first, and one more after "I did
  not get any email";
- at least `MINIMUM_WAIT_BETWEEN_LINKS` between two links;
- once that many links went out within `WAIT_AFTER_THE_LAST_LINK` of each other,
  the next link waits `WAIT_AFTER_THE_LAST_LINK` after the last one.

The rule counts requests per email address, whether an account has that
address or not, so its answer never tells whether an email exists.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

MAXIMUM_LINKS_IN_A_ROW = 2
MINIMUM_WAIT_BETWEEN_LINKS = timedelta(minutes=2)
WAIT_AFTER_THE_LAST_LINK = timedelta(hours=24)


@dataclass(frozen=True, slots=True)
class PasswordResetLinkAllowance:
    """When the next link may be asked for, and how many links are left before the long wait."""

    next_request_allowed_at: datetime
    links_left: int


def allowance_after(request_times_latest_first: Sequence[datetime]) -> PasswordResetLinkAllowance | None:
    """What the requests so far allow (the latest first). None when there was no request: one may be made now."""
    if not request_times_latest_first:
        return None
    latest = request_times_latest_first[0]
    in_a_row = [time for time in request_times_latest_first[:MAXIMUM_LINKS_IN_A_ROW] if latest - time < WAIT_AFTER_THE_LAST_LINK]
    if len(in_a_row) >= MAXIMUM_LINKS_IN_A_ROW:
        return PasswordResetLinkAllowance(latest + WAIT_AFTER_THE_LAST_LINK, links_left=0)
    return PasswordResetLinkAllowance(latest + MINIMUM_WAIT_BETWEEN_LINKS, links_left=MAXIMUM_LINKS_IN_A_ROW - len(in_a_row))
