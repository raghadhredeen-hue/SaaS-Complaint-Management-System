"""The organization's time zone (step 7b): where its plan month starts, and the zone its pages show times in.

An IANA name ("Asia/Damascus"), checked with `zoneinfo`; on Windows `zoneinfo` needs the `tzdata`
package, a dependency of Core Service. A new organization chooses it when it is created or registers
itself; its tenant admin changes it in the profile.
"""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from core_service.tenant_setup.tenant_profile import DEFAULT_TENANT_TIME_ZONE
from core_service.tenant_setup.tenant_setup_domain_errors import TenantTimeZoneUnknown

__all__ = ["DEFAULT_TENANT_TIME_ZONE", "day_start_in_utc", "ensure_known_time_zone", "month_start_in_utc", "tenant_today"]
MAXIMUM_TIME_ZONE_LENGTH = 64


def ensure_known_time_zone(name: str) -> str:
    """The name without surrounding spaces, or `TenantTimeZoneUnknown`."""
    cleaned = name.strip()
    if not cleaned or len(cleaned) > MAXIMUM_TIME_ZONE_LENGTH:
        raise TenantTimeZoneUnknown(name)
    try:
        ZoneInfo(cleaned)
    except (ZoneInfoNotFoundError, ValueError):
        raise TenantTimeZoneUnknown(name) from None
    return cleaned


def month_start_in_utc(time_zone: str, now: datetime) -> tuple[date, datetime]:
    """The first day of the month `now` falls in, in `time_zone`, and its local midnight as a UTC instant."""
    zone = ZoneInfo(time_zone)
    local_now = now.astimezone(zone)
    first_day = local_now.date().replace(day=1)
    local_midnight = datetime(first_day.year, first_day.month, 1, tzinfo=zone)
    return first_day, local_midnight.astimezone(UTC)


def tenant_today(time_zone: str, now: datetime) -> date:
    """Today in the tenant's calendar: the day a complaint's due date is measured against (FR-34)."""
    return now.astimezone(ZoneInfo(time_zone)).date()



def day_start_in_utc(time_zone: str, day: date) -> datetime:
    """The local midnight that starts `day` in `time_zone`, as a UTC instant (a report's period, FR-24)."""
    return datetime(day.year, day.month, day.day, tzinfo=ZoneInfo(time_zone)).astimezone(UTC)
