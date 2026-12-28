"""Complaint submission (FR-10): the customer's complaint is registered as `new`, the first row of
its first status transition names the customer, and the tenant's analysis request leaves only after the commit.

Sprint 4 (automatic analysis): the status transition recorder takes no complaint status writer until the status
changes return (Sprint 5).
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.complaint_api.complaint_api_dependencies import get_complaint_submission
from core_service.complaint_api.complaint_submission import ComplaintSubmission
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintSubmitted
from core_service.complaint_lifecycle.complaint_enums import (
    ComplaintStatus,
    DepartmentRoutingState,
    PriorityAssignmentState,
)
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
from core_service.event_publisher_consumer.analysis_request_building import ComplaintAnalysisRequestBuilder
from core_service.event_publisher_consumer.analysis_request_publishing import subscribe_analysis_request_publishing
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tenant_setup.department import Department
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_account_and_settings_readers import InMemoryAiAnalysisSettingsRepository
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_complaint_status_transition_repository import (
    InMemoryComplaintStatusTransitionRepository,
)
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository

TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")
BILLING = Department(uuid4(), "الفوترة", "Billing", "فاتورة", True)


class RecordingIntegrationEventPublisher:
    def __init__(self) -> None:
        self.published: list[object] = []

    def publish_integration_event(self, event) -> None:
        self.published.append(event)


@pytest.fixture
def submitted_events() -> list[ComplaintSubmitted]:
    return []


@pytest.fixture
def world(seeded_priority_levels, submitted_events):
    complaints = InMemoryComplaintRecordRepository()
    transitions = InMemoryComplaintStatusTransitionRepository()
    publisher = RecordingIntegrationEventPublisher()
    subscriptions = DomainEventSubscriptions()
    subscribe_analysis_request_publishing(subscriptions, publisher)
    subscriptions.subscribe_in_transaction(ComplaintSubmitted, submitted_events.append)
    dispatcher = DomainEventDispatcher(subscriptions)
    submission = ComplaintSubmission(
        complaints,
        ComplaintStatusTransitionRecorder(
            transitions, ComplaintStatusTransitionPolicy(), dispatcher, lambda: datetime.now(UTC)
        ),
        ComplaintAnalysisRequestBuilder(
            InMemoryDepartmentRepository([BILLING]),
            InMemoryPriorityLevelRepository(seeded_priority_levels),
            InMemoryAiAnalysisSettingsRepository(),
        ),
        dispatcher,
    )
    return complaints, transitions, publisher, dispatcher, submission


def test_a_submitted_complaint_is_new_and_waits_for_its_analysis(world) -> None:
    complaints, _, _, _, submission = world
    customer_id = uuid4()

    submitted = submission.submit_complaint(TENANT, customer_id, "  فاتورة مضاعفة ", " خُصم المبلغ مرتين ")

    stored = complaints.complaints[submitted.complaint_id]
    assert (stored.complaint_title, stored.complaint_description) == ("فاتورة مضاعفة", "خُصم المبلغ مرتين")
    assert stored.status is ComplaintStatus.NEW
    assert stored.department_routing_state is DepartmentRoutingState.AWAITING_ANALYSIS
    assert stored.priority_assignment_state is PriorityAssignmentState.AWAITING_ANALYSIS
    assert submitted.reference_number == "C-000001"


def test_the_first_status_transition_is_the_registration_by_the_customer(world) -> None:
    _, transitions, _, _, submission = world
    customer_id = uuid4()

    submitted = submission.submit_complaint(TENANT, customer_id, "عنوان", "وصف")

    [registration] = transitions.list_transitions_of_complaint(submitted.complaint_id)
    assert (registration.previous_status, registration.new_status) == (None, ComplaintStatus.NEW)
    assert registration.changed_by_account_id == customer_id


def test_the_analysis_request_leaves_after_the_commit_with_the_tenant_snapshot(world) -> None:
    _, _, publisher, dispatcher, submission = world

    submitted = submission.submit_complaint(TENANT, uuid4(), "عنوان", "وصف")
    assert publisher.published == []

    dispatcher.run_after_commit_subscribers()
    [event] = publisher.published
    assert (event.complaint_id, event.tenant_slug) == (submitted.complaint_id, "north-telecom")
    assert [item.department_id for item in event.analysis_context.active_departments] == [BILLING.department_id]


def test_the_submission_fires_complaint_submitted_in_its_transaction_for_the_notifications(world, submitted_events) -> None:
    *_, submission = world
    customer_id = uuid4()

    submitted = submission.submit_complaint(TENANT, customer_id, " فاتورة مضاعفة ", "وصف")

    assert submitted_events == [  # before any commit: the emails are queued with the complaint
        ComplaintSubmitted(submitted.complaint_id, "C-000001", "فاتورة مضاعفة", customer_id),
    ]


def test_nothing_is_published_when_the_submission_rolls_back(world) -> None:
    _, _, publisher, dispatcher, submission = world

    submission.submit_complaint(TENANT, uuid4(), "عنوان", "وصف")
    dispatcher.discard_after_commit_subscribers()
    dispatcher.run_after_commit_subscribers()

    assert publisher.published == []


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.TENANT_ADMIN])
def test_only_a_customer_submits_nobody_on_their_behalf(world, account_type) -> None:
    *_, submission = world
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(account_type)
    client = TestClient(http_test_application(authenticated, {
        get_complaint_submission: lambda: submission, resolve_request_tenant: lambda: TENANT,
    }))

    response = client.post("/api/v1/complaints", json={"complaint_title": "عنوان", "complaint_description": "وصف"})

    assert response.status_code == 403


def test_the_customer_receives_the_reference_number(world) -> None:
    *_, submission = world
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(AccountType.CUSTOMER)
    client = TestClient(http_test_application(authenticated, {
        get_complaint_submission: lambda: submission, resolve_request_tenant: lambda: TENANT,
    }))

    response = client.post("/api/v1/complaints", json={"complaint_title": "عنوان", "complaint_description": "وصف"})

    assert response.status_code == 201
    assert response.json()["reference_number"] == "C-000001"
    assert client.post("/api/v1/complaints", json={"complaint_title": "", "complaint_description": "وصف"}).status_code == 422


def _limited_submission(world, counter, limit):
    from core_service.subscription_limits.subscription_limit_enforcement import SubscriptionLimitEnforcement

    complaints, transitions, _publisher, dispatcher, submission = world
    limited = ComplaintSubmission(
        complaints, submission._complaint_status_transition_recorder, submission._complaint_analysis_request_builder,
        dispatcher, subscription_limit_enforcement=SubscriptionLimitEnforcement(counter, lambda: "Asia/Damascus"),
    )
    from dataclasses import replace
    return limited, replace(TENANT, subscription_plan_limit=limit)


def test_a_complaint_past_the_monthly_limit_is_refused_and_nothing_is_stored(world) -> None:
    from core_service.subscription_limits.subscription_plan import SubscriptionPlanLimit
    from core_service.platform_administration.platform_administration_domain_errors import TenantMonthlyComplaintLimitReached
    from core_service.tests.subscription_limits.test_subscription_limit_enforcement import CountingCounter

    limited, tenant = _limited_submission(world, CountingCounter(complaints=2), SubscriptionPlanLimit(None, 2))
    with pytest.raises(TenantMonthlyComplaintLimitReached):
        limited.submit_complaint(tenant, uuid4(), "عنوان", "وصف")
    assert world[0].complaints == {}


def test_the_complaint_that_reaches_the_limit_dispatches_the_monthly_event(world) -> None:
    from core_service.complaint_lifecycle.complaint_domain_events import MonthlyComplaintLimitReached
    from core_service.subscription_limits.subscription_plan import SubscriptionPlanLimit
    from core_service.tests.subscription_limits.test_subscription_limit_enforcement import CountingCounter

    reached: list[MonthlyComplaintLimitReached] = []
    world[3]._subscriptions.subscribe_in_transaction(MonthlyComplaintLimitReached, reached.append)
    limited, tenant = _limited_submission(world, CountingCounter(complaints=1), SubscriptionPlanLimit(None, 2))
    limited.submit_complaint(tenant, uuid4(), "عنوان", "وصف")
    assert [event.maximum for event in reached] == [2]


# ---- D17: the complaint type the customer chose -------------------------------------------------------------


def _typed_submission(world, seeded_priority_levels):
    from core_service.tenant_setup.complaint_type import ComplaintType
    from core_service.tenant_setup.complaint_type_selection import ComplaintTypeSelection
    from core_service.tests.in_memory_repositories.in_memory_complaint_type_repository import InMemoryComplaintTypeRepository

    complaints, _transitions, _publisher, dispatcher, submission = world
    level = seeded_priority_levels[-1]
    double_charge = ComplaintType(uuid4(), BILLING.department_id, "خصم مضاعف", "Double charge", level.priority_level_id, True)
    stopped = ComplaintType(uuid4(), BILLING.department_id, "نوع موقوف", "Stopped", level.priority_level_id, False)
    typed = ComplaintSubmission(
        complaints, submission._complaint_status_transition_recorder, submission._complaint_analysis_request_builder,
        dispatcher, complaint_type_selection=ComplaintTypeSelection(
            InMemoryComplaintTypeRepository([double_charge, stopped]), InMemoryDepartmentRepository([BILLING])),
    )
    return typed, double_charge, stopped


def test_the_chosen_type_is_stored_and_its_level_leaves_in_the_snapshot(world, seeded_priority_levels) -> None:
    complaints, _, publisher, dispatcher, _ = world
    typed, double_charge, _ = _typed_submission(world, seeded_priority_levels)

    submitted = typed.submit_complaint(TENANT, uuid4(), "عنوان", "وصف", complaint_type_id=double_charge.complaint_type_id)
    dispatcher.run_after_commit_subscribers()

    assert complaints.complaints[submitted.complaint_id].complaint_type_id == double_charge.complaint_type_id
    [event] = publisher.published
    assert event.analysis_context.complaint_type_priority_level_id == double_charge.priority_level_id


def test_without_a_type_the_snapshot_carries_none(world, seeded_priority_levels) -> None:
    complaints, _, publisher, dispatcher, _ = world
    typed, _, _ = _typed_submission(world, seeded_priority_levels)

    submitted = typed.submit_complaint(TENANT, uuid4(), "عنوان", "وصف")
    dispatcher.run_after_commit_subscribers()

    assert complaints.complaints[submitted.complaint_id].complaint_type_id is None
    assert publisher.published[0].analysis_context.complaint_type_priority_level_id is None


def test_a_type_that_cannot_be_chosen_is_refused_and_nothing_is_stored(world, seeded_priority_levels) -> None:
    from core_service.tenant_setup.tenant_setup_domain_errors import ComplaintTypeNotSelectable

    complaints = world[0]
    typed, _, stopped = _typed_submission(world, seeded_priority_levels)

    for complaint_type_id in (stopped.complaint_type_id, uuid4()):
        with pytest.raises(ComplaintTypeNotSelectable):
            typed.submit_complaint(TENANT, uuid4(), "عنوان", "وصف", complaint_type_id=complaint_type_id)
    assert complaints.complaints == {}


def test_the_customer_sends_the_type_over_http_and_a_refused_type_names_what_to_fix(world, seeded_priority_levels) -> None:
    typed, double_charge, stopped = _typed_submission(world, seeded_priority_levels)
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(AccountType.CUSTOMER)
    client = TestClient(http_test_application(authenticated, {
        get_complaint_submission: lambda: typed, resolve_request_tenant: lambda: TENANT,
    }))
    body = {"complaint_title": "عنوان", "complaint_description": "وصف"}

    accepted = client.post("/api/v1/complaints", json={**body, "complaint_type_id": str(double_charge.complaint_type_id)})
    refused = client.post("/api/v1/complaints", json={**body, "complaint_type_id": str(stopped.complaint_type_id)})

    assert accepted.status_code == 201
    assert (refused.status_code, refused.json()["error_code"]) == (422, "complaint_type_not_selectable")
