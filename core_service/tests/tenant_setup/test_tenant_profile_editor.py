"""The tenant admin's event (FR-08): filling in the organization's profile form stores it and dispatches `TenantProfileRevised`.

The tenant admin never submits a complaint; this form is their event source,
as the complaint form is the customer's.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.notifications_and_audit.audit_log_entry import AuditLogAction
from core_service.notifications_and_audit.audit_log_recording import AuditLogRecorder, subscribe_audit_log_recording
from core_service.tenant_setup.tenant_profile import TenantProfile
from core_service.tenant_setup.tenant_profile_editing import TenantProfileEditor
from core_service.tenant_setup.tenant_setup_domain_events import TenantProfileRevised
from core_service.tests.in_memory_repositories.in_memory_audit_log_repository import InMemoryAuditLogRepository
from core_service.tests.in_memory_repositories.in_memory_tenant_profile_repository import InMemoryTenantProfileRepository

NOW = datetime(2026, 11, 18, 20, 0, tzinfo=UTC)
TENANT_ADMIN_ID = uuid4()
REGISTERED = TenantProfile(organization_name_ar="North Telecom", organization_name_en="North Telecom")
FILLED_IN = TenantProfile(
    organization_name_ar="شركة الشمال للاتصالات", organization_name_en="North Telecom",
    contact_email="care@north.example", contact_phone_number="+963 11 222 3333",
    postal_address="دمشق، شارع بغداد", working_hours="الأحد إلى الخميس، 8:00 إلى 16:00",
)


@pytest.fixture
def profiles() -> InMemoryTenantProfileRepository:
    return InMemoryTenantProfileRepository(REGISTERED)


@pytest.fixture
def dispatched_events() -> list[object]:
    return []


@pytest.fixture
def editor(profiles, dispatched_events) -> TenantProfileEditor:
    subscriptions = DomainEventSubscriptions()
    subscriptions.subscribe_in_transaction(TenantProfileRevised, dispatched_events.append)
    return TenantProfileEditor(profiles, DomainEventDispatcher(subscriptions), current_time=lambda: NOW)


def test_filling_in_the_form_stores_it_with_when_and_by_whom(editor, profiles) -> None:
    stored = editor.revise_tenant_profile(FILLED_IN, TENANT_ADMIN_ID)

    assert stored.profile == FILLED_IN
    assert profiles.stored == stored
    assert (stored.revised_at, stored.revised_by_account_id) == (NOW, TENANT_ADMIN_ID)
    assert profiles.lock_count == 1  # two admins saving at once are handled one after the other


def test_saving_the_form_fires_the_tenant_admin_s_event_with_what_changed(editor, dispatched_events) -> None:
    editor.revise_tenant_profile(FILLED_IN, TENANT_ADMIN_ID)

    [event] = dispatched_events
    assert event == TenantProfileRevised(REGISTERED, FILLED_IN, TENANT_ADMIN_ID)
    assert event.changed_values() == {  # the English name did not change
        "organization_name_ar": "شركة الشمال للاتصالات",
        "contact_email": "care@north.example",
        "contact_phone_number": "+963 11 222 3333",
        "postal_address": "دمشق، شارع بغداد",
        "working_hours": "الأحد إلى الخميس، 8:00 إلى 16:00",
    }


def test_saving_the_same_values_again_changes_and_fires_nothing(editor, profiles, dispatched_events) -> None:
    editor.revise_tenant_profile(FILLED_IN, TENANT_ADMIN_ID)

    editor.revise_tenant_profile(FILLED_IN, uuid4())

    assert len(dispatched_events) == 1
    assert profiles.save_count == 1
    assert profiles.stored.revised_by_account_id == TENANT_ADMIN_ID


def test_the_audit_log_records_the_event_without_a_complaint() -> None:
    audit_log = InMemoryAuditLogRepository()
    subscriptions = DomainEventSubscriptions()
    subscribe_audit_log_recording(subscriptions, AuditLogRecorder(audit_log, current_time=lambda: NOW))
    editor = TenantProfileEditor(InMemoryTenantProfileRepository(REGISTERED), DomainEventDispatcher(subscriptions))

    editor.revise_tenant_profile(
        TenantProfile(organization_name_ar="North Telecom", organization_name_en="North Telecom", working_hours="24/7"),
        TENANT_ADMIN_ID,
    )

    [entry] = audit_log.entries
    assert (entry.complaint_id, entry.audit_log_action, entry.performed_by_account_id) == (
        None, AuditLogAction.TENANT_PROFILE_REVISED, TENANT_ADMIN_ID,
    )
    assert entry.action_details == {"working_hours": "24/7"}
