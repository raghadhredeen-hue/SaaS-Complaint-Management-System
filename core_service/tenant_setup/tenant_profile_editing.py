"""`TenantProfileEditor`: the tenant admin fills in the organization's profile form (FR-08).

Saving the form is the tenant admin's event, as submitting a complaint is the
customer's. In one transaction it:
1. locks the profile row and reads the current values;
2. stores the new values, with when and by whom;
3. dispatches `TenantProfileRevised` when at least one value changed. The audit
   log reacts to it in the same transaction (ADR-007); saving the same values
   again records nothing.
The form's format rules (required names, lengths, email and phone shapes) are
checked by the request DTO before this runs.
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher
from core_service.repositories.tenant_setup.tenant_profile_repository_protocols import TenantProfileWriter
from core_service.tenant_setup.tenant_profile import StoredTenantProfile, TenantProfile
from core_service.tenant_setup.tenant_setup_domain_events import TenantProfileRevised
from core_service.tenant_setup.tenant_time_zone import ensure_known_time_zone


class TenantProfileEditor:
    def __init__(
        self,
        tenant_profile_writer: TenantProfileWriter,
        domain_event_dispatcher: DomainEventDispatcher,
        current_time: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._tenant_profile_writer = tenant_profile_writer
        self._domain_event_dispatcher = domain_event_dispatcher
        self._current_time = current_time

    def revise_tenant_profile(
        self, revised_profile: TenantProfile, revised_by_account_id: UUID, *, keep_current_time_zone: bool = False
    ) -> StoredTenantProfile:
        """`keep_current_time_zone`: the form was sent without a time zone, so the saved one stays."""
        current = self._tenant_profile_writer.lock_tenant_profile()
        time_zone = current.profile.time_zone if keep_current_time_zone else ensure_known_time_zone(revised_profile.time_zone)
        revised_profile = replace(revised_profile, time_zone=time_zone)
        if revised_profile == current.profile:
            return current
        revised_at = self._current_time()
        self._tenant_profile_writer.save_tenant_profile(revised_profile, revised_at, revised_by_account_id)
        self._domain_event_dispatcher.dispatch(
            TenantProfileRevised(current.profile, revised_profile, revised_by_account_id)
        )
        return StoredTenantProfile(revised_profile, revised_at, revised_by_account_id)
