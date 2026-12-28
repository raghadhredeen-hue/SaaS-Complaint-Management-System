"""FR-09 over HTTP: the tenant admin publishes the form; the customer fills the published version when submitting;
every party reads the answers with the labels of the version filled. Errors in the one error format.

Sprint 4 (automatic analysis): the status transition recorder takes no complaint status writer until the status
changes return (Sprint 5).
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import get_complaint_visibility_check
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_api.complaint_api_dependencies import (
    get_complaint_form_answer_reading,
    get_complaint_form_publishing,
    get_complaint_submission,
)
from core_service.complaint_api.complaint_submission import ComplaintSubmission
from core_service.complaint_lifecycle.complaint_domain_events import ComplaintAnalysisRequested
from core_service.complaint_lifecycle.complaint_status_transition_recording import ComplaintStatusTransitionRecorder
from core_service.complaint_lifecycle.complaint_status_transition_rules import ComplaintStatusTransitionPolicy
from core_service.dynamic_form_engine.complaint_form_answer_reading import ComplaintFormAnswerReading
from core_service.dynamic_form_engine.complaint_form_answers_storage import subscribe_complaint_form_answers_storage
from core_service.dynamic_form_engine.complaint_form_publishing import ComplaintFormPublishing
from core_service.event_publisher_consumer.analysis_request_building import ComplaintAnalysisRequestBuilder
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_account_and_settings_readers import InMemoryAiAnalysisSettingsRepository
from core_service.tests.in_memory_repositories.in_memory_complaint_form_answers_repository import (
    InMemoryComplaintFormAnswersRepository,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_form_version_repository import (
    InMemoryComplaintFormVersionRepository,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_complaint_status_transition_repository import (
    InMemoryComplaintStatusTransitionRepository,
)
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository

TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")
CUSTOMER = account_with(AccountType.CUSTOMER)
EMPLOYEE = account_with(AccountType.TENANT_EMPLOYEE)
TENANT_ADMIN = account_with(AccountType.TENANT_ADMIN)
ACCOUNT_FIELD = {"field_type": "text", "label_ar": "رقم الحساب", "label_en": "Account number", "is_required": True}
AMOUNT_FIELD = {"field_type": "number", "label_ar": "المبلغ", "label_en": "Amount"}
DAY_FIELD = {"field_type": "date", "label_ar": "تاريخ الحادثة", "label_en": "Incident date"}


class Setting:
    def __init__(self, priority_levels) -> None:
        self.complaints = InMemoryComplaintRecordRepository()
        self.forms = InMemoryComplaintFormVersionRepository()
        self.form_answers = InMemoryComplaintFormAnswersRepository()
        self.analysis_requests: list[ComplaintAnalysisRequested] = []
        subscriptions = DomainEventSubscriptions()
        subscriptions.subscribe_in_transaction(ComplaintAnalysisRequested, self.analysis_requests.append)
        subscribe_complaint_form_answers_storage(subscriptions, self.form_answers)
        self.dispatcher = dispatcher = DomainEventDispatcher(subscriptions)
        self.submission = ComplaintSubmission(
            self.complaints,
            ComplaintStatusTransitionRecorder(
                InMemoryComplaintStatusTransitionRepository(), ComplaintStatusTransitionPolicy(),
                dispatcher, lambda: datetime.now(UTC),
            ),
            ComplaintAnalysisRequestBuilder(
                InMemoryDepartmentRepository([]), InMemoryPriorityLevelRepository(priority_levels),
                InMemoryAiAnalysisSettingsRepository(),
            ),
            dispatcher,
            complaint_form_version_reader=self.forms,
        )
        self.publishing = ComplaintFormPublishing(self.forms, self.forms)
        self.reading = ComplaintFormAnswerReading(self.form_answers, self.forms)

    def submission_then_commit(self):
        """As the unit of work does: the request's change, then the after-commit reactions (the answers' storage)."""
        yield self.submission
        self.dispatcher.run_after_commit_subscribers()


@pytest.fixture
def setting(seeded_priority_levels) -> Setting:
    return Setting(seeded_priority_levels)


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = TENANT_ADMIN
    return authenticated


@pytest.fixture
def client(setting, authenticated) -> TestClient:
    return TestClient(http_test_application(authenticated, {
        get_complaint_submission: setting.submission_then_commit,
        get_complaint_form_publishing: lambda: setting.publishing,
        get_complaint_form_answer_reading: lambda: setting.reading,
        get_complaint_visibility_check: lambda: ComplaintVisibilityCheck(setting.complaints),
        resolve_request_tenant: lambda: TENANT,
    }))


def _publish(client, *fields):
    return client.put("/api/v1/complaint-form", json={"fields": list(fields)})


def _submit(client, authenticated, form, answers):
    authenticated.account = CUSTOMER
    return client.post("/api/v1/complaints", json={
        "complaint_title": "خصم مكرر", "complaint_description": "خُصم المبلغ مرتين.",
        "form_version_id": form["complaint_form_version_id"], "form_answers": answers,
    })


def test_without_a_form_the_complaint_is_its_title_and_description(client, authenticated, setting) -> None:
    authenticated.account = CUSTOMER
    form = client.get("/api/v1/complaint-form").json()

    submitted = client.post("/api/v1/complaints", json={"complaint_title": "عنوان", "complaint_description": "وصف"})

    assert form == {"complaint_form_version_id": None, "version_number": None, "published_at": None, "fields": [], "maximum_fields": 20}
    assert submitted.status_code == 201
    assert client.get(f"/api/v1/complaints/{submitted.json()['complaint_id']}/form-answers").json() == []


def test_the_tenant_admin_publishes_and_the_customer_fills_the_published_form(client, authenticated, setting) -> None:
    published = _publish(client, ACCOUNT_FIELD, AMOUNT_FIELD, DAY_FIELD)
    assert published.status_code == 200
    form = published.json()
    assert (form["version_number"], [f["label_ar"] for f in form["fields"]]) == (1, ["رقم الحساب", "المبلغ", "تاريخ الحادثة"])
    keys = [field["key"] for field in form["fields"]]

    submitted = _submit(client, authenticated, form, {keys[0]: "77-1234", keys[1]: 1500, keys[2]: "2026-11-20"})

    assert submitted.status_code == 201
    complaint_id = submitted.json()["complaint_id"]
    for account in (CUSTOMER, TENANT_ADMIN):
        authenticated.account = account
        answers = client.get(f"/api/v1/complaints/{complaint_id}/form-answers").json()
        assert [(a["label_ar"], a["field_type"], a["answer"]) for a in answers] == [
            ("رقم الحساب", "text", "77-1234"), ("المبلغ", "number", 1500), ("تاريخ الحادثة", "date", "2026-11-20"),
        ]
    request = setting.analysis_requests[0].complaint_created
    assert "77-1234" not in request.model_dump_json()  # the answers never leave Core Service (ADR-017)


def test_a_later_version_does_not_change_what_an_old_complaint_says(client, authenticated, setting) -> None:
    form = _publish(client, ACCOUNT_FIELD).json()
    key = form["fields"][0]["key"]
    complaint_id = _submit(client, authenticated, form, {key: "77-1234"}).json()["complaint_id"]

    authenticated.account = TENANT_ADMIN
    renamed = _publish(client, {**ACCOUNT_FIELD, "key": key, "label_ar": "رقم الاشتراك"}).json()
    answers = client.get(f"/api/v1/complaints/{complaint_id}/form-answers").json()

    assert renamed["version_number"] == 2 and renamed["fields"][0]["key"] == key
    assert [a["label_ar"] for a in answers] == ["رقم الحساب"]


def test_a_customer_who_filled_an_older_version_is_asked_to_load_the_form_again(client, authenticated) -> None:
    old = _publish(client, ACCOUNT_FIELD).json()
    _publish(client, ACCOUNT_FIELD, AMOUNT_FIELD)

    stale = _submit(client, authenticated, old, {old["fields"][0]["key"]: "1"})
    without_form = client.post("/api/v1/complaints", json={"complaint_title": "عنوان", "complaint_description": "وصف"})

    assert (stale.status_code, stale.json()["error_code"]) == (409, "complaint_form_version_outdated")
    assert (without_form.status_code, without_form.json()["error_code"]) == (409, "complaint_form_version_outdated")


def test_answers_that_do_not_fit_are_refused_field_by_field(client, authenticated, setting) -> None:
    form = _publish(client, ACCOUNT_FIELD, AMOUNT_FIELD).json()
    account_key, amount_key = (field["key"] for field in form["fields"])

    response = _submit(client, authenticated, form, {amount_key: "كثير"})

    assert response.status_code == 422
    assert response.json() == {"error_code": "complaint_form_answers_invalid", "details": {
        "problems": {account_key: "required", amount_key: "not_a_number"},
    }}
    assert setting.complaints.complaints == {}


@pytest.mark.parametrize("account", [EMPLOYEE, CUSTOMER], ids=["employee", "customer"])
def test_only_the_tenant_admin_publishes_the_form(client, authenticated, account) -> None:
    authenticated.account = account

    assert _publish(client, ACCOUNT_FIELD).status_code == 403


@pytest.mark.parametrize("field", [
    {**ACCOUNT_FIELD, "label_ar": "  "}, {**ACCOUNT_FIELD, "label_en": "x" * 101}, {**ACCOUNT_FIELD, "field_type": "file"},
])
def test_a_field_needs_both_labels_and_a_known_type(client, field) -> None:
    assert _publish(client, field).status_code == 422


def test_a_rule_of_the_form_is_named_in_the_refusal(client) -> None:
    key = _publish(client, ACCOUNT_FIELD).json()["fields"][0]["key"]

    response = _publish(client, {**ACCOUNT_FIELD, "key": key, "field_type": "number"})

    assert response.json() == {"error_code": "complaint_form_definition_invalid", "details": {
        "reason": "field_type_changed", "field_key": key,
    }}


def test_another_customer_does_not_find_the_answers(client, authenticated) -> None:
    form = _publish(client, ACCOUNT_FIELD).json()
    complaint_id = _submit(client, authenticated, form, {form["fields"][0]["key"]: "1"}).json()["complaint_id"]
    authenticated.account = account_with(AccountType.CUSTOMER)

    assert client.get(f"/api/v1/complaints/{complaint_id}/form-answers").status_code == 404
