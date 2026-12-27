"""FR-37: the customer follows the stages of their complaint, but never sees who on the staff made a change or why.

Sprint 3 (complaint submission): the registration is the only stage (`null → new`). The staff's view, with who made
each change and why, and the later stages return with the complaint handling (Sprint 5).
"""

import json
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintNotFound
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus as Status
from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
    get_complaint_status_transition_listing_query,
)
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
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_complaint_status_transition_repository import (
    InMemoryComplaintStatusTransitionRepository,
)

STAFF_ONLY_FIELDS = {"changed_by_account_id", "changed_by_display_name", "transition_reason"}


@pytest.fixture
def registered_complaint_transitions():
    complaints = InMemoryComplaintRecordRepository()
    transitions = InMemoryComplaintStatusTransitionRepository()
    recorder = ComplaintStatusTransitionRecorder(
        transitions, ComplaintStatusTransitionPolicy(), DomainEventDispatcher(DomainEventSubscriptions()),
        lambda: datetime.now(UTC),
    )
    complaint = complaints.add_complaint()
    recorder.record_registration(complaint.complaint_id, complaint.customer_account_id)
    query = ComplaintStatusTransitionListingQuery(ComplaintVisibilityCheck(complaints), transitions)
    return complaint, query


def _account(account_type: AccountType, account_id=None) -> AuthenticatedAccount:
    return AuthenticatedAccount(account_id or uuid4(), account_type, frozenset())


def _sent_fields(responses) -> set[str]:
    return {field for response in responses for field in json.loads(response.model_dump_json())}


def test_the_customer_sees_every_stage_with_its_time_but_not_who_or_why(registered_complaint_transitions) -> None:
    complaint, query = registered_complaint_transitions
    customer = _account(AccountType.CUSTOMER, complaint.customer_account_id)

    responses = status_transition_responses_for(query.list_transitions_visible_to(customer, complaint.complaint_id))

    assert [(entry.previous_status, entry.new_status) for entry in responses] == [(None, Status.NEW)]
    assert all(isinstance(entry, ComplaintStatusTransitionForCustomerResponse) for entry in responses)
    assert _sent_fields(responses) == {"complaint_status_transition_id", "previous_status", "new_status", "changed_at"}
    assert not STAFF_ONLY_FIELDS & set(ComplaintStatusTransitionForCustomerResponse.model_fields)


def test_another_customer_is_told_the_complaint_does_not_exist(registered_complaint_transitions) -> None:
    complaint, query = registered_complaint_transitions

    with pytest.raises(ComplaintNotFound):
        query.list_transitions_visible_to(_account(AccountType.CUSTOMER), complaint.complaint_id)


def test_transitions_of_a_missing_complaint_are_not_found(registered_complaint_transitions) -> None:
    complaint, query = registered_complaint_transitions

    with pytest.raises(ComplaintNotFound):
        query.list_transitions_visible_to(_account(AccountType.CUSTOMER, complaint.customer_account_id), uuid4())


def test_over_http_the_customer_reads_the_timeline_and_the_staff_are_refused(registered_complaint_transitions) -> None:
    complaint, query = registered_complaint_transitions
    authenticated = AuthenticatedAccountHolder()
    client = TestClient(http_test_application(authenticated, {get_complaint_status_transition_listing_query: lambda: query}))
    path = f"/api/v1/complaints/{complaint.complaint_id}/status-transitions"

    authenticated.account = account_with(AccountType.CUSTOMER, account_id=complaint.customer_account_id)
    [entry] = client.get(path).json()
    authenticated.account = account_with(AccountType.TENANT_ADMIN)
    refused = client.get(path)

    assert (entry["previous_status"], entry["new_status"]) == (None, "new")
    assert not STAFF_ONLY_FIELDS & set(entry)
    assert refused.status_code == 403
