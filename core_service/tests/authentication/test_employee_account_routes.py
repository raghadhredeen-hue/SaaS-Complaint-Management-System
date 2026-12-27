"""The HTTP routes of employee accounts (FR-06, FR-07): only the tenant admin uses them, every employee has a
role, and the email cannot be edited."""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.user_accounts.employee_account_activation import EmployeeAccountActivation
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import (
    get_employee_account_activation,
    get_employee_account_management,
    get_employee_account_reader,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tests.authentication.test_employee_account_management import (
    BILLING,
    CLOSED,
    CLOSING_ONLY,
    SUPPORT,
    EmployeeBench,
)
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_role_repository import DEFAULT_ROLE_ID
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import (
    InMemoryComplaintRecordRepository,
)
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryPermissionDelegationRepository,
)

TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")


class ActivationBench(EmployeeBench):
    """The employees bench, plus the complaints and delegations that deactivation reads and changes (FR-06)."""

    def __init__(self) -> None:
        super().__init__()
        self.complaints = InMemoryComplaintRecordRepository()
        self.delegations = InMemoryPermissionDelegationRepository()
        self.activation = EmployeeAccountActivation(
            self.accounts, self.complaints, self.delegations, DomainEventDispatcher(DomainEventSubscriptions())
        )


@pytest.fixture
def bench() -> ActivationBench:
    return ActivationBench()


@pytest.fixture
def holder() -> AuthenticatedAccountHolder:
    holder = AuthenticatedAccountHolder()
    holder.account = account_with(AccountType.TENANT_ADMIN)
    return holder


@pytest.fixture
def client(bench, holder) -> TestClient:
    return TestClient(http_test_application(holder, {
        resolve_request_tenant: lambda: TENANT,
        get_employee_account_management: lambda: bench.management,
        get_employee_account_reader: lambda: bench.accounts,
        get_employee_account_activation: lambda: bench.activation,
    }))


def _body(**changes) -> dict:
    return {"display_name": "سارة الأحمد", "email": "sara@north.test", "department_id": str(BILLING.department_id),
            "role_id": str(DEFAULT_ROLE_ID), "preferred_language": "en", **changes}


def test_creating_answers_201_with_the_employee_and_the_list_shows_them(client, bench, holder) -> None:
    response = client.post("/api/v1/employees", json=_body())

    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["display_name"], body["email"], body["department_id"], body["role_id"], body["preferred_language"]) == (
        "سارة الأحمد", "sara@north.test", str(BILLING.department_id), str(DEFAULT_ROLE_ID), "en"
    )
    assert bench.created[0].created_by_account_id == holder.account.account_id
    assert bench.created[0].set_password_url not in response.text  # the link goes by email only
    listed = client.get("/api/v1/employees").json()
    assert [(item["account_id"], item["email"], item["preferred_language"]) for item in listed] == [
        (body["account_id"], "sara@north.test", "en")
    ]


def test_editing_answers_with_the_revised_employee(client) -> None:
    created = client.post("/api/v1/employees", json=_body()).json()

    response = client.patch(f"/api/v1/employees/{created['account_id']}", json={
        "department_id": str(SUPPORT.department_id), "display_name": "سارة أحمد", "role_id": str(CLOSING_ONLY.role_id),
    })

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["department_id"], body["display_name"], body["email"], body["role_id"]) == (
        str(SUPPORT.department_id), "سارة أحمد", "sara@north.test", str(CLOSING_ONLY.role_id)
    )


@pytest.mark.parametrize(
    ("changes", "status_code", "error_code"),
    [({"email": "TAKEN@north.test"}, 409, "email_already_registered"),
     ({"email": "no-domain@north"}, 422, "email_address_invalid"),
     ({"department_id": str(CLOSED.department_id)}, 422, "employee_department_not_assignable"),
     ({"department_id": None}, 422, "request_invalid"),
     ({"role_id": str(uuid4())}, 422, "employee_role_not_assignable"),
     ({"role_id": None}, 422, "request_invalid"),
     ({"display_name": "   "}, 422, "request_invalid"),
     ({"password": "chosen-by-admin"}, 422, "request_invalid")],
    ids=["email_taken", "email_invalid", "department_inactive", "department_missing", "role_unknown", "role_missing",
         "name_blank", "no_password"],
)
def test_creation_refusals_carry_the_code_the_page_translates(client, changes, status_code, error_code) -> None:
    response = client.post("/api/v1/employees", json=_body(**changes))

    assert (response.status_code, response.json()["error_code"]) == (status_code, error_code)


@pytest.mark.parametrize(
    ("account_id", "body", "status_code", "error_code"),
    [("created", {"email": "new@north.test"}, 422, "request_invalid"),
     ("unknown", {"display_name": "اسم"}, 404, "employee_account_not_found"),
     ("created", {"department_id": str(CLOSED.department_id)}, 422, "employee_department_not_assignable"),
     ("created", {"role_id": str(uuid4())}, 422, "employee_role_not_assignable")],
    ids=["email_cannot_change", "unknown_employee", "department_inactive", "role_unknown"],
)
def test_edit_refusals_carry_the_code_the_page_translates(client, account_id, body, status_code, error_code) -> None:
    created = client.post("/api/v1/employees", json=_body()).json()
    target = created["account_id"] if account_id == "created" else str(uuid4())

    response = client.patch(f"/api/v1/employees/{target}", json=body)

    assert (response.status_code, response.json()["error_code"]) == (status_code, error_code)


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER], ids=["employee", "customer"])
def test_only_the_tenant_admin_manages_employees(client, holder, bench, account_type) -> None:
    holder.account = account_with(account_type)

    responses = [client.get("/api/v1/employees"), client.post("/api/v1/employees", json=_body()),
                 client.patch(f"/api/v1/employees/{uuid4()}", json={"display_name": "اسم"})]

    assert [(item.status_code, item.json()["error_code"]) for item in responses] == [(403, "account_lacks_permission")] * 3
    assert bench.created == []


def test_the_list_hides_inactive_employees_unless_asked(client) -> None:
    kept = client.post("/api/v1/employees", json=_body()).json()
    gone = client.post("/api/v1/employees", json=_body(email="omar@north.test", display_name="عمر")).json()
    client.post(f"/api/v1/employees/{gone['account_id']}/deactivation")

    active_only = client.get("/api/v1/employees").json()
    everyone = client.get("/api/v1/employees", params={"include_inactive": "true"}).json()

    assert [(item["account_id"], item["is_active"]) for item in active_only] == [(kept["account_id"], True)]
    assert sorted((item["account_id"], item["is_active"]) for item in everyone) == sorted(
        [(kept["account_id"], True), (gone["account_id"], False)]
    )


def test_deactivation_and_reactivation_answer_the_account(client) -> None:
    created = client.post("/api/v1/employees", json=_body()).json()

    deactivated = client.post(f"/api/v1/employees/{created['account_id']}/deactivation")
    reactivated = client.post(f"/api/v1/employees/{created['account_id']}/reactivation")

    assert (deactivated.status_code, deactivated.json()["is_active"]) == (200, False), deactivated.text
    assert (reactivated.status_code, reactivated.json()["is_active"]) == (200, True), reactivated.text
    assert reactivated.json()["email"] == "sara@north.test"


def test_deactivation_refusal_carries_the_count(client, bench) -> None:
    created = client.post("/api/v1/employees", json=_body()).json()
    complaint = bench.complaints.add_complaint(status=ComplaintStatus.NEW)
    bench.complaints.assign_employee(complaint.complaint_id, UUID(created["account_id"]))

    response = client.post(f"/api/v1/employees/{created['account_id']}/deactivation")

    assert response.status_code == 409, response.text
    body = response.json()
    assert (body["error_code"], body["details"]["unclosed_assigned_complaint_count"]) == (
        "employee_has_unclosed_assigned_complaints", 1
    )


@pytest.mark.parametrize("action", ["deactivation", "reactivation"])
def test_an_unknown_employee_is_404(client, action) -> None:
    response = client.post(f"/api/v1/employees/{uuid4()}/{action}")

    assert (response.status_code, response.json()["error_code"]) == (404, "employee_account_not_found")


@pytest.mark.parametrize("account_type", [AccountType.TENANT_EMPLOYEE, AccountType.CUSTOMER], ids=["employee", "customer"])
def test_only_the_tenant_admin_reaches_the_activation_routes(client, holder, account_type) -> None:
    created = client.post("/api/v1/employees", json=_body()).json()
    holder.account = account_with(account_type)

    responses = [client.post(f"/api/v1/employees/{created['account_id']}/deactivation"),
                 client.post(f"/api/v1/employees/{created['account_id']}/reactivation"),
                 client.get("/api/v1/employees", params={"include_inactive": "true"})]

    assert [(item.status_code, item.json()["error_code"]) for item in responses] == [(403, "account_lacks_permission")] * 3


def test_a_deactivated_employee_is_refused_on_the_next_request(client, bench) -> None:
    """Their access token is still valid, but the account is read on every request (FR-06)."""
    from core_service.authentication.access_token_dependency import get_access_token_claims
    from core_service.authentication.access_token_issuance import AccessTokenClaims
    from core_service.authentication.account_permission_codes import AccountPermissionCodes
    from core_service.authentication.authenticated_account_dependency import get_authenticated_account
    from core_service.authentication.authentication_dependencies import (
        get_account_permission_codes,
        get_active_user_account_reader,
    )

    created = client.post("/api/v1/employees", json=_body()).json()
    employee_application = http_test_application(AuthenticatedAccountHolder(), {
        resolve_request_tenant: lambda: TENANT,
        get_access_token_claims: lambda: AccessTokenClaims(UUID(created["account_id"]), TENANT.tenant_id, 1),
        get_active_user_account_reader: lambda: bench.accounts,
        get_account_permission_codes: lambda: AccountPermissionCodes(bench.delegations, bench.roles),
    })
    del employee_application.dependency_overrides[get_authenticated_account]  # the real check, as in production
    employee = TestClient(employee_application)
    assert employee.get("/api/v1/me").status_code == 200

    client.post(f"/api/v1/employees/{created['account_id']}/deactivation")

    response = employee.get("/api/v1/me")
    assert (response.status_code, response.json()["error_code"]) == (401, "authentication_required")
