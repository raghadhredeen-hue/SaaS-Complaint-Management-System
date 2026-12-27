"""The organization's time zone (step 7b): the start of its plan month, and the times its pages show.

The month starts at local midnight of its first day, whatever the offset; a name the server does not
know is refused with its own code; the tenant admin changes it with the rest of the profile.
"""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_setup.tenant_profile import TenantProfile
from core_service.tenant_setup.tenant_profile_editing import TenantProfileEditor
from core_service.tenant_setup.tenant_setup_domain_errors import TenantTimeZoneUnknown
from core_service.tenant_setup.tenant_setup_domain_events import TenantProfileRevised
from core_service.tenant_setup.tenant_time_zone import (
    DEFAULT_TENANT_TIME_ZONE,
    ensure_known_time_zone,
    month_start_in_utc,
)
from core_service.tests.in_memory_repositories.in_memory_tenant_profile_repository import InMemoryTenantProfileRepository


def test_the_month_starts_at_local_midnight() -> None:
    # 00:30 on 1 December in Damascus is 21:30 UTC on 30 November: already the new month there.
    day, start = month_start_in_utc("Asia/Damascus", datetime(2026, 11, 30, 21, 30, tzinfo=UTC))
    assert day == date(2026, 12, 1) and start == datetime(2026, 11, 30, 21, 0, tzinfo=UTC)


def test_an_hour_earlier_it_is_still_the_previous_month_in_damascus() -> None:
    day, start = month_start_in_utc("Asia/Damascus", datetime(2026, 11, 30, 20, 30, tzinfo=UTC))
    assert day == date(2026, 11, 1) and start == datetime(2026, 10, 31, 21, 0, tzinfo=UTC)


def test_utc_month_start() -> None:
    assert month_start_in_utc("UTC", datetime(2026, 2, 14, 9, 0, tzinfo=UTC)) == (
        date(2026, 2, 1), datetime(2026, 2, 1, tzinfo=UTC))


def test_a_name_the_server_does_not_know_is_refused_clearly() -> None:
    with pytest.raises(TenantTimeZoneUnknown):
        ensure_known_time_zone("Not/AZone")
    with pytest.raises(TenantTimeZoneUnknown):
        ensure_known_time_zone("")
    assert ensure_known_time_zone(" Asia/Damascus ") == "Asia/Damascus"


def test_a_profile_starts_in_damascus() -> None:
    assert TenantProfile().time_zone == DEFAULT_TENANT_TIME_ZONE == "Asia/Damascus"


def test_the_tenant_admin_changes_the_time_zone_in_the_profile() -> None:
    events: list[TenantProfileRevised] = []
    subscriptions = DomainEventSubscriptions()
    subscriptions.subscribe_in_transaction(TenantProfileRevised, events.append)
    profiles = InMemoryTenantProfileRepository(TenantProfile(organization_name_ar="س", organization_name_en="S"))
    editor = TenantProfileEditor(profiles, DomainEventDispatcher(subscriptions))
    editor.revise_tenant_profile(
        TenantProfile(organization_name_ar="س", organization_name_en="S", time_zone=" Europe/Berlin "), uuid4())
    assert profiles.get_tenant_profile().profile.time_zone == "Europe/Berlin"
    assert events[0].changed_values() == {"time_zone": "Europe/Berlin"}


def test_the_editor_refuses_an_unknown_time_zone() -> None:
    editor = TenantProfileEditor(InMemoryTenantProfileRepository(TenantProfile()), DomainEventDispatcher(DomainEventSubscriptions()))
    with pytest.raises(TenantTimeZoneUnknown):
        editor.revise_tenant_profile(TenantProfile(organization_name_ar="س", organization_name_en="S", time_zone="Mars/Base"), uuid4())
