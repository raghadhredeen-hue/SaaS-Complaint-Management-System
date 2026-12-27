"""Complaint types over HTTP (D17): only the tenant admin defines and revises them; every account reads the selectable ones."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.tenant_setup.complaint_type_editing import ComplaintTypeEditor
from core_service.tenant_setup.complaint_type_selection import ComplaintTypeSelection
from core_service.tenant_setup.department import Department
from core_service.tenant_setup.priority_level import default_priority_levels
from core_service.tenant_setup.tenant_setup_dependencies import (
    get_complaint_type_editor,
    get_complaint_type_reader,
    get_complaint_type_selection,
    get_department_reader,
)
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_complaint_type_repository import InMemoryComplaintTypeRepository
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository

CARDS = Department(uuid4(), "البطاقات", "Cards", "", True)
CLOSED = Department(uuid4(), "قسم موقوف", "Closed", "", False)
HIGH, MEDIUM, LOW = default_priority_levels()


def _declined(department=CARDS, level=MEDIUM) -> dict:
    return {"department_id": str(department.department_id), "name_ar": "رفض البطاقة عند الدفع",
            "name_en": "Card declined at payment", "priority_level_id": str(level.priority_level_id)}


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = account_with(AccountType.TENANT_ADMIN)
    return authenticated


@pytest.fixture
def client(authenticated) -> TestClient:
    types = InMemoryComplaintTypeRepository()
    departments = InMemoryDepartmentRepository([CARDS, CLOSED])
    levels = InMemoryPriorityLevelRepository([HIGH, MEDIUM, LOW])
    return TestClient(http_test_application(authenticated, {
        get_complaint_type_reader: lambda: types,
        get_complaint_type_selection: lambda: ComplaintTypeSelection(types, departments),
        get_complaint_type_editor: lambda: ComplaintTypeEditor(types, departments, levels),
        get_department_reader: lambda: departments,
    }))


def test_the_tenant_admin_defines_revises_and_deactivates_a_type(client) -> None:
    created = client.post("/api/v1/complaint-types", json=_declined())
    assert created.status_code == 201
    complaint_type_id = created.json()["complaint_type_id"]

    raised = client.patch(f"/api/v1/complaint-types/{complaint_type_id}", json={"priority_level_id": str(HIGH.priority_level_id)})
    stopped = client.patch(f"/api/v1/complaint-types/{complaint_type_id}", json={"is_active": False})

    assert raised.json()["priority_level_id"] == str(HIGH.priority_level_id)
    assert stopped.json()["is_active"] is False
    assert client.get("/api/v1/complaint-types").json() == []
    assert [item["name_en"] for item in client.get("/api/v1/complaint-types?include_inactive=true").json()] == [
        "Card declined at payment"]


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER])
def test_nobody_but_the_tenant_admin_defines_or_revises_types(client, authenticated, account_type) -> None:
    complaint_type_id = client.post("/api/v1/complaint-types", json=_declined()).json()["complaint_type_id"]
    authenticated.account = account_with(account_type)

    defined = client.post("/api/v1/complaint-types", json={**_declined(), "name_ar": "أخرى", "name_en": "Other"})
    revised = client.patch(f"/api/v1/complaint-types/{complaint_type_id}", json={"is_active": False})
    inactive_listed = client.get("/api/v1/complaint-types?include_inactive=true")

    assert [defined.status_code, revised.status_code, inactive_listed.status_code] == [403, 403, 403]
    assert defined.json()["error_code"] == "account_lacks_permission"


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER])
def test_every_account_reads_the_selectable_types(client, authenticated, account_type) -> None:
    client.post("/api/v1/complaint-types", json=_declined())
    authenticated.account = account_with(account_type)

    listed = client.get("/api/v1/complaint-types")

    assert listed.status_code == 200
    assert [(item["name_ar"], item["department_id"]) for item in listed.json()] == [
        ("رفض البطاقة عند الدفع", str(CARDS.department_id))]


def test_a_customer_who_cannot_list_departments_still_groups_the_types_by_their_department_names(
    client, authenticated
) -> None:
    client.post("/api/v1/complaint-types", json=_declined())
    authenticated.account = account_with(AccountType.CUSTOMER)

    [listed] = client.get("/api/v1/complaint-types").json()

    assert (listed["department_name_ar"], listed["department_name_en"]) == ("البطاقات", "Cards")


def test_refusals_name_what_to_fix(client) -> None:
    client.post("/api/v1/complaint-types", json=_declined())

    taken = client.post("/api/v1/complaint-types", json=_declined())
    stopped_department = client.post("/api/v1/complaint-types", json={**_declined(CLOSED), "name_en": "X", "name_ar": "س"})
    unknown_level = client.post("/api/v1/complaint-types", json={**_declined(), "name_en": "Y", "name_ar": "ص",
                                                                 "priority_level_id": str(uuid4())})
    unknown_type = client.patch(f"/api/v1/complaint-types/{uuid4()}", json={"is_active": False})

    assert (taken.status_code, taken.json()["error_code"]) == (409, "complaint_type_name_taken")
    assert (stopped_department.status_code, stopped_department.json()["error_code"]) == (
        422, "complaint_type_department_not_assignable")
    assert (unknown_level.status_code, unknown_level.json()["error_code"]) == (
        422, "complaint_type_priority_level_not_assignable")
    assert (unknown_type.status_code, unknown_type.json()["error_code"]) == (404, "complaint_type_not_found")
