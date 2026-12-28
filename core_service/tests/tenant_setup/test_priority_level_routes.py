from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.authentication.permission_catalog import PermissionCode
from core_service.tenant_setup.priority_level_editing import PriorityLevelEditor
from core_service.tenant_setup.priority_level_set_validation import PriorityLevelSetValidator
from core_service.tenant_setup.tenant_setup_dependencies import get_priority_level_editor, get_priority_level_reader
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository

TENANT_ADMIN = account_with(AccountType.TENANT_ADMIN, PermissionCode.PRIORITY_LEVELS_MANAGE)


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    return AuthenticatedAccountHolder()


@pytest.fixture
def client(authenticated, seeded_priority_levels) -> TestClient:
    repository = InMemoryPriorityLevelRepository(seeded_priority_levels)
    application = http_test_application(authenticated, {
        get_priority_level_reader: lambda: repository,
        get_priority_level_editor: lambda: PriorityLevelEditor(repository, PriorityLevelSetValidator()),
    })
    return TestClient(application)


def test_staff_list_active_levels_ranked_with_numeric_thresholds(client) -> None:
    response = client.get("/api/v1/priority-levels")

    assert response.status_code == 200
    assert [(level["name_en"], level["urgency_rank"], level["minimum_urgency_score"]) for level in response.json()] == [
        ("High", 1, 0.7), ("Medium", 2, 0.4), ("Low", 3, 0.0),
    ]


@pytest.mark.parametrize(
    ("account", "path"),
    [
        (account_with(AccountType.CUSTOMER), "/api/v1/priority-levels"),
        (account_with(AccountType.TENANT_EMPLOYEE), "/api/v1/priority-levels?include_inactive=true"),
    ],
    ids=["customer_lists_levels", "employee_lists_inactive_levels"],
)
def test_reading_outside_the_account_rights_is_forbidden(client, authenticated, account, path) -> None:
    authenticated.account = account

    response = client.get(path)

    assert response.status_code == 403
    assert response.json()["error_code"] == "account_lacks_permission"


def test_tenant_admin_defines_a_level_and_receives_the_whole_set(client, authenticated) -> None:
    authenticated.account = TENANT_ADMIN

    response = client.post(
        "/api/v1/priority-levels",
        json={"name_ar": "حرجة", "name_en": "Critical", "minimum_urgency_score": 0.9, "trigger_keywords": ["حريق"]},
    )

    assert response.status_code == 201
    assert [level["name_en"] for level in response.json()] == ["Critical", "High", "Medium", "Low"]


def test_employee_without_the_permission_cannot_define_a_level(client) -> None:
    response = client.post(
        "/api/v1/priority-levels", json={"name_ar": "س", "name_en": "X", "minimum_urgency_score": 0.9}
    )

    assert response.status_code == 403


def test_refused_set_names_the_rule_it_breaks(client, authenticated) -> None:
    authenticated.account = TENANT_ADMIN

    response = client.post(
        "/api/v1/priority-levels", json={"name_ar": "مكررة", "name_en": "Duplicate", "minimum_urgency_score": 0.4}
    )

    assert response.status_code == 422
    assert response.json() == {"error_code": "priority_level_set_invalid", "details": {"reason": "urgency_score_coverage"}}


def test_revising_an_unknown_level_is_not_found(client, authenticated) -> None:
    authenticated.account = TENANT_ADMIN

    response = client.patch(f"/api/v1/priority-levels/{uuid4()}", json={"name_en": "Nothing"})

    assert response.status_code == 404
    assert response.json()["error_code"] == "priority_level_not_found"


def test_the_client_cannot_send_an_urgency_rank(client, authenticated) -> None:
    authenticated.account = TENANT_ADMIN

    response = client.post(
        "/api/v1/priority-levels",
        json={"name_ar": "س", "name_en": "X", "minimum_urgency_score": 0.9, "urgency_rank": 1},
    )

    assert response.status_code == 422


def test_a_level_holds_the_days_to_the_due_date_which_a_revision_changes_or_clears(client, authenticated) -> None:
    """FR-34: the default due date of a complaint at this level; null sets none."""
    authenticated.account = TENANT_ADMIN

    defined = client.post("/api/v1/priority-levels", json={
        "name_ar": "حرجة", "name_en": "Critical", "minimum_urgency_score": 0.9, "due_within_days": 2,
    }).json()
    critical = next(level for level in defined if level["name_en"] == "Critical")
    path = f"/api/v1/priority-levels/{critical['priority_level_id']}"
    changed = client.patch(path, json={"due_within_days": 5}).json()
    renamed = client.patch(path, json={"name_en": "Very high"}).json()  # a revision without the field keeps it
    cleared = client.patch(path, json={"due_within_days": None}).json()

    def days(levels, level_id=critical["priority_level_id"]):
        return next(level["due_within_days"] for level in levels if level["priority_level_id"] == level_id)

    assert (critical["due_within_days"], days(changed), days(renamed), days(cleared)) == (2, 5, 5, None)
    assert {level["due_within_days"] for level in defined if level["name_en"] != "Critical"} == {None}


@pytest.mark.parametrize("due_within_days", [0, 366, 1.5])
def test_the_days_to_the_due_date_stay_between_1_and_365(client, authenticated, due_within_days) -> None:
    authenticated.account = TENANT_ADMIN

    response = client.post("/api/v1/priority-levels", json={
        "name_ar": "حرجة", "name_en": "Critical", "minimum_urgency_score": 0.9, "due_within_days": due_within_days,
    })

    assert response.status_code == 422
    assert response.json()["error_code"] == "request_invalid"
