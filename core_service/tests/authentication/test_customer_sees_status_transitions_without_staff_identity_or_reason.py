"""Status transitions (FR-16, FR-37): the customer and staff see every stage; only staff see who and why."""

import json
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core_service.authentication.account_type import AccountType
from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintNotFound
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus as Status
from core_service.complaint_lifecycle.complaint_lifecycle_schemas import (
    ComplaintStatusTransitionForCustomerResponse,
    status_transition_responses_for,
)
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.repositories.complaint_lifecycle.complaint_status_transition_listing_query import (
    ComplaintStatusTransitionListingQuery,
)
from core_service.tests.in_memory_repositories.in_memory_account_and_settings_readers import InMemoryAccountDisplayNameReader
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_complaint_status_transition_repository import (
    InMemoryComplaintStatusTransitionRepository,
)

STAFF_ONLY_FIELDS = {"changed_by_account_id", "changed_by_display_name", "transition_reason"}
EMPLOYEE_ID = uuid4()


@pytest.fixture
def reopened_complaint_transitions():
    complaints = InMemoryComplaintRecordRepository()
    transitions = InMemoryComplaintStatusTransitionRepository()
    display_names = InMemoryAccountDisplayNameReader({EMPLOYEE_ID: "موظف الفوترة"})
    recorder = ComplaintStatusTransitionRecorder(
        complaints, transitions, ComplaintStatusTransitionPolicy(), DomainEventDispatcher(DomainEventSubscriptions()),
        lambda: datetime.now(UTC),
    )
    complaint = complaints.add_complaint(status=Status.RESOLVED)
    recorder.record_transition(complaint.complaint_id, Status.IN_PROGRESS, EMPLOYEE_ID, "ملاحظة داخلية: العميل صعب")
    query = ComplaintStatusTransitionListingQuery(ComplaintVisibilityCheck(complaints), transitions, display_names)
    return complaint, query, display_names


def _account(account_type: AccountType, account_id=None) -> AuthenticatedAccount:
    return AuthenticatedAccount(account_id or uuid4(), account_type, frozenset())


def _sent_fields(responses) -> set[str]:
    return {field for response in responses for field in json.loads(response.model_dump_json())}


def test_staff_see_who_changed_the_status_when_and_why(reopened_complaint_transitions) -> None:
    complaint, query, _ = reopened_complaint_transitions

    [entry] = status_transition_responses_for(
        query.list_transitions_visible_to(_account(AccountType.TENANT_ADMIN), complaint.complaint_id)
    )

    assert entry.transition_reason == "ملاحظة داخلية: العميل صعب"
    assert entry.changed_by_account_id == EMPLOYEE_ID
    assert entry.changed_by_display_name == "موظف الفوترة"
    assert entry.changed_at is not None


def test_the_customer_sees_every_stage_with_its_time_but_not_who_or_why(reopened_complaint_transitions) -> None:
    complaint, query, display_names = reopened_complaint_transitions
    customer = _account(AccountType.CUSTOMER, complaint.customer_account_id)

    responses = status_transition_responses_for(query.list_transitions_visible_to(customer, complaint.complaint_id))

    assert [(entry.previous_status, entry.new_status) for entry in responses] == [(Status.RESOLVED, Status.IN_PROGRESS)]
    assert all(isinstance(entry, ComplaintStatusTransitionForCustomerResponse) for entry in responses)
    assert _sent_fields(responses) == {"complaint_status_transition_id", "previous_status", "new_status", "changed_at"}
    assert not STAFF_ONLY_FIELDS & set(ComplaintStatusTransitionForCustomerResponse.model_fields)
    assert display_names.read_count == 0  # staff names are never even read for a customer


def test_another_customer_is_told_the_complaint_does_not_exist(reopened_complaint_transitions) -> None:
    complaint, query, _ = reopened_complaint_transitions

    with pytest.raises(ComplaintNotFound):
        query.list_transitions_visible_to(_account(AccountType.CUSTOMER), complaint.complaint_id)


def test_transitions_of_a_missing_complaint_are_not_found(reopened_complaint_transitions) -> None:
    _, query, _ = reopened_complaint_transitions

    with pytest.raises(ComplaintNotFound):
        query.list_transitions_visible_to(_account(AccountType.TENANT_ADMIN), uuid4())
