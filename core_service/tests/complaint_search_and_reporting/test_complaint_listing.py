"""Reading complaints (FR-20, FR-21, FR-37): one list path for everyone; each account gets only its scope and fields.

Search, filters, order and pages narrow the scope; they never widen it. The
Arabic normalization of the search is tested on PostgreSQL
(`test_complaint_search_on_postgresql.py`).

Sprint 3 (complaint submission): the customer's list and complaint, their order and pages (FR-37), and the staff
refused until their reading returns with the complaint handling (Sprint 5). The staff's scopes and fields, search,
filters and due dates return with Sprints 5 and 6.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.complaint_lifecycle.complaint_listing_criteria import COMPLAINT_LISTING_PAGE_SIZE
from core_service.complaint_search_and_reporting.complaint_search_and_reporting_dependencies import (
    get_complaint_listing_query,
)
from core_service.repositories.complaint_search_and_reporting.complaint_listing_query import ComplaintListingQuery
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository

BILLING = uuid4()
BILLING_EMPLOYEE_ID, SUPPORT_EMPLOYEE_ID = uuid4(), uuid4()
STAFF_ONLY_FIELDS = {
    "customer_account_id", "department_routing_state", "department_id", "priority_assignment_state", "priority_level_id",
    "assigned_employee_account_id", "due_date", "is_overdue",
}


@pytest.fixture
def complaints() -> InMemoryComplaintRecordRepository:
    return InMemoryComplaintRecordRepository()


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    return AuthenticatedAccountHolder()


@pytest.fixture
def client(authenticated, complaints) -> TestClient:
    return TestClient(http_test_application(authenticated, {
        get_complaint_listing_query: lambda: ComplaintListingQuery(complaints),
    }))


@pytest.fixture
def three_complaints(complaints):
    customer_id = uuid4()
    return {
        "billing": complaints.add_complaint(
            customer_account_id=customer_id, department_id=BILLING, assigned_employee_account_id=BILLING_EMPLOYEE_ID,
            reference_number="C-000001",
        ),
        "support": complaints.add_complaint(assigned_employee_account_id=SUPPORT_EMPLOYEE_ID, reference_number="C-000002"),
        "unassigned": complaints.add_complaint(reference_number="C-000003"),
    }, customer_id


def test_a_customer_lists_only_their_own_complaints_without_staff_fields(client, authenticated, three_complaints) -> None:
    _, customer_id = three_complaints
    authenticated.account = account_with(AccountType.CUSTOMER, account_id=customer_id)

    [complaint] = client.get("/api/v1/complaints").json()["complaints"]

    assert complaint["reference_number"] == "C-000001"
    assert not STAFF_ONLY_FIELDS & set(complaint)


def test_another_customer_s_complaint_is_not_found(client, authenticated, three_complaints) -> None:
    complaints, customer_id = three_complaints
    authenticated.account = account_with(AccountType.CUSTOMER, account_id=customer_id)

    own = client.get(f"/api/v1/complaints/{complaints['billing'].complaint_id}")
    other = client.get(f"/api/v1/complaints/{complaints['support'].complaint_id}")
    missing = client.get(f"/api/v1/complaints/{uuid4()}")

    assert own.status_code == 200 and not STAFF_ONLY_FIELDS & set(own.json())
    assert [other.status_code, missing.status_code] == [404, 404]


@pytest.mark.parametrize("account_type", [AccountType.TENANT_ADMIN, AccountType.TENANT_EMPLOYEE])
def test_the_staff_read_no_complaint_until_their_reading_returns(client, authenticated, three_complaints, account_type) -> None:
    complaints, _ = three_complaints
    authenticated.account = account_with(account_type, account_id=BILLING_EMPLOYEE_ID)

    assert client.get("/api/v1/complaints").status_code == 403
    assert client.get(f"/api/v1/complaints/{complaints['billing'].complaint_id}").status_code == 403


def test_the_list_is_one_page_with_the_total_count(client, authenticated, complaints) -> None:
    customer_id = uuid4()
    authenticated.account = account_with(AccountType.CUSTOMER, account_id=customer_id)
    start = datetime(2026, 11, 1, tzinfo=UTC)
    for number in range(1, COMPLAINT_LISTING_PAGE_SIZE + 6):
        complaints.add_complaint(
            customer_account_id=customer_id, reference_number=f"C-{number:06d}", submitted_at=start + timedelta(hours=number)
        )

    first = client.get("/api/v1/complaints").json()
    second = client.get("/api/v1/complaints", params={"page_number": 2}).json()

    assert (first["total_count"], first["page_number"], first["page_size"]) == (COMPLAINT_LISTING_PAGE_SIZE + 5, 1, 20)
    assert first["complaints"][0]["reference_number"] == f"C-{COMPLAINT_LISTING_PAGE_SIZE + 5:06d}"  # newest first
    assert [item["reference_number"] for item in second["complaints"]] == [f"C-{number:06d}" for number in range(5, 0, -1)]


def test_the_oldest_first_order_reverses_the_list(client, authenticated, complaints) -> None:
    customer_id = uuid4()
    authenticated.account = account_with(AccountType.CUSTOMER, account_id=customer_id)
    start = datetime(2026, 11, 1, tzinfo=UTC)
    for number in (1, 2, 3):
        complaints.add_complaint(
            customer_account_id=customer_id, reference_number=f"C-00000{number}", submitted_at=start + timedelta(days=number)
        )

    listed = client.get("/api/v1/complaints", params={"order": "oldest_first"}).json()["complaints"]

    assert [item["reference_number"] for item in listed] == ["C-000001", "C-000002", "C-000003"]


@pytest.mark.parametrize("query", [{"page_number": 0}, {"order": "sideways"}])
def test_invalid_listing_queries_are_refused(client, authenticated, query) -> None:
    authenticated.account = account_with(AccountType.CUSTOMER)

    assert client.get("/api/v1/complaints", params=query).status_code == 422
