"""Reading complaints (FR-20, FR-21, FR-37): one list path for everyone; each account gets only its scope and fields.

Search, filters, order and pages narrow the scope; they never widen it. The
Arabic normalization of the search is tested on PostgreSQL
(`test_complaint_search_on_postgresql.py`).

Sprint 4 (automatic analysis): the scopes, the customer's and the staff's fields, order and pages. The assignee,
the due date and being overdue (Sprint 5), search and filters (Sprint 6) return with their sprints; an employee's
assignment is set by the test data until then.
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


def _listed(client, **query) -> set[str]:
    return {item["reference_number"] for item in client.get("/api/v1/complaints", params=query).json()["complaints"]}


def test_the_tenant_admin_lists_every_complaint(client, authenticated, three_complaints) -> None:
    authenticated.account = account_with(AccountType.TENANT_ADMIN)

    assert _listed(client) == {"C-000001", "C-000002", "C-000003"}


def test_an_employee_lists_only_the_complaints_assigned_to_them(client, authenticated, three_complaints) -> None:
    authenticated.account = account_with(AccountType.TENANT_EMPLOYEE, account_id=BILLING_EMPLOYEE_ID)

    assert _listed(client) == {"C-000001"}


def test_an_employee_with_nothing_assigned_lists_nothing(client, authenticated, three_complaints) -> None:
    authenticated.account = account_with(AccountType.TENANT_EMPLOYEE)

    assert _listed(client) == set()


def test_a_customer_lists_only_their_own_complaints_without_staff_fields(client, authenticated, three_complaints) -> None:
    _, customer_id = three_complaints
    authenticated.account = account_with(AccountType.CUSTOMER, account_id=customer_id)

    [complaint] = client.get("/api/v1/complaints").json()["complaints"]

    assert complaint["reference_number"] == "C-000001"
    assert not STAFF_ONLY_FIELDS & set(complaint)


def test_one_complaint_outside_the_scope_is_not_found(client, authenticated, three_complaints) -> None:
    complaints, _ = three_complaints
    authenticated.account = account_with(AccountType.TENANT_EMPLOYEE, account_id=BILLING_EMPLOYEE_ID)

    support = client.get(f"/api/v1/complaints/{complaints['support'].complaint_id}")
    billing = client.get(f"/api/v1/complaints/{complaints['billing'].complaint_id}")

    unassigned = client.get(f"/api/v1/complaints/{complaints['unassigned'].complaint_id}")

    assert [support.status_code, unassigned.status_code] == [404, 404]
    assert billing.status_code == 200
    assert billing.json()["department_id"] == str(BILLING)


def test_the_list_is_one_page_with_the_total_count(client, authenticated, complaints) -> None:
    authenticated.account = account_with(AccountType.TENANT_ADMIN)
    start = datetime(2026, 11, 1, tzinfo=UTC)
    for number in range(1, COMPLAINT_LISTING_PAGE_SIZE + 6):
        complaints.add_complaint(reference_number=f"C-{number:06d}", submitted_at=start + timedelta(hours=number))

    first = client.get("/api/v1/complaints").json()
    second = client.get("/api/v1/complaints", params={"page_number": 2}).json()

    assert (first["total_count"], first["page_number"], first["page_size"]) == (COMPLAINT_LISTING_PAGE_SIZE + 5, 1, 20)
    assert first["complaints"][0]["reference_number"] == f"C-{COMPLAINT_LISTING_PAGE_SIZE + 5:06d}"  # newest first
    assert [item["reference_number"] for item in second["complaints"]] == [f"C-{number:06d}" for number in range(5, 0, -1)]


def test_the_oldest_first_order_reverses_the_list(client, authenticated, complaints) -> None:
    authenticated.account = account_with(AccountType.TENANT_ADMIN)
    start = datetime(2026, 11, 1, tzinfo=UTC)
    for number in (1, 2, 3):
        complaints.add_complaint(reference_number=f"C-00000{number}", submitted_at=start + timedelta(days=number))

    listed = client.get("/api/v1/complaints", params={"order": "oldest_first"}).json()["complaints"]

    assert [item["reference_number"] for item in listed] == ["C-000001", "C-000002", "C-000003"]


@pytest.mark.parametrize("query", [{"page_number": 0}, {"order": "by_priority"}])
def test_invalid_listing_queries_are_refused(client, authenticated, query) -> None:
    authenticated.account = account_with(AccountType.TENANT_ADMIN)

    assert client.get("/api/v1/complaints", params=query).status_code == 422
