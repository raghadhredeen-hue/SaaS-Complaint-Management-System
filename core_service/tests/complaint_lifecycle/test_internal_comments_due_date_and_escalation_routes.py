"""FR-18, FR-34, FR-39 over HTTP: who may reach each route, and the errors in the one error format."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import (
    get_account_display_name_reader,
    get_complaint_visibility_check,
)
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.authentication.permission_catalog import PermissionCode
from core_service.complaint_lifecycle.complaint_due_date_management import ComplaintDueDateManagement
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.complaint_lifecycle.complaint_escalation import ComplaintEscalationRecorder
from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import (
    get_complaint_due_date_management,
    get_complaint_escalation_recorder,
    get_internal_comment_posting,
)
from core_service.complaint_lifecycle.internal_comment_posting import InternalCommentPosting
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_setup.priority_level import PriorityLevel
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_account_and_settings_readers import InMemoryAccountDisplayNameReader
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository
from core_service.tests.in_memory_repositories.in_memory_internal_comment_and_escalation_repositories import (
    InMemoryComplaintEscalationRepository,
    InMemoryInternalCommentRepository,
)
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository

NOW = datetime(2026, 11, 25, 9, 0, tzinfo=UTC)  # 25 November in Damascus too
EMPLOYEE = account_with(AccountType.TENANT_EMPLOYEE)  # the default role's codes
OTHER_EMPLOYEE = account_with(AccountType.TENANT_EMPLOYEE)
EMPLOYEE_WITHOUT_CODES = account_with(AccountType.TENANT_EMPLOYEE, PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD)
TENANT_ADMIN = account_with(AccountType.TENANT_ADMIN)
CUSTOMER = account_with(AccountType.CUSTOMER)


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


class Setting:
    def __init__(self) -> None:
        self.clock = Clock()
        self.complaints = InMemoryComplaintRecordRepository()
        dispatcher = DomainEventDispatcher(DomainEventSubscriptions())
        comments = InMemoryInternalCommentRepository()
        self.posting = InternalCommentPosting(comments, comments, dispatcher, self.clock)
        level = PriorityLevel(EMPLOYEE.account_id, "عاجلة", "Urgent", Decimal("0"), (), False, True, 2)
        self.due_dates = ComplaintDueDateManagement(
            self.complaints, InMemoryPriorityLevelRepository([level]), lambda: "Asia/Damascus", dispatcher, self.clock
        )
        self.escalations = ComplaintEscalationRecorder(
            InMemoryComplaintEscalationRepository(self.complaints), dispatcher, self.clock
        )
        self.complaint = self.complaints.add_complaint(
            customer_account_id=CUSTOMER.account_id, assigned_employee_account_id=EMPLOYEE.account_id,
            status=ComplaintStatus.IN_PROGRESS,
        )


@pytest.fixture
def setting() -> Setting:
    return Setting()


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = EMPLOYEE
    return authenticated


@pytest.fixture
def client(setting, authenticated) -> TestClient:
    names = InMemoryAccountDisplayNameReader({EMPLOYEE.account_id: "موظف الفوترة", TENANT_ADMIN.account_id: "مدير الجهة"})
    return TestClient(http_test_application(authenticated, {
        get_internal_comment_posting: lambda: setting.posting,
        get_complaint_due_date_management: lambda: setting.due_dates,
        get_complaint_escalation_recorder: lambda: setting.escalations,
        get_complaint_visibility_check: lambda: ComplaintVisibilityCheck(setting.complaints),
        get_account_display_name_reader: lambda: names,
    }))


def _path(setting, *rest) -> str:
    return "/".join([f"/api/v1/complaints/{setting.complaint.complaint_id}", *map(str, rest)])


# ---- internal comments -------------------------------------------------------------------------------------

def test_the_assigned_employee_and_the_tenant_admin_write_and_read_internal_comments(client, setting, authenticated) -> None:
    written = client.post(_path(setting, "internal-comments"), json={"comment_text": "  اتصلت بالزبون  "})
    authenticated.account = TENANT_ADMIN
    client.post(_path(setting, "internal-comments"), json={"comment_text": "تابع غدًا"})

    listed = client.get(_path(setting, "internal-comments")).json()

    assert written.status_code == 201
    assert written.json()["comment_text"] == "اتصلت بالزبون"  # trimmed
    assert written.json()["change_window_ends_at"] == "2026-11-25T09:15:00Z"
    assert [(item["comment_text"], item["written_by_display_name"]) for item in listed] == [
        ("اتصلت بالزبون", "موظف الفوترة"), ("تابع غدًا", "مدير الجهة"),
    ]


def test_the_customer_never_reaches_the_internal_comments(client, setting, authenticated) -> None:
    authenticated.account = CUSTOMER

    read = client.get(_path(setting, "internal-comments"))
    written = client.post(_path(setting, "internal-comments"), json={"comment_text": "أنا الزبون"})

    assert [read.status_code, written.status_code] == [403, 403]


def test_an_employee_the_complaint_is_not_assigned_to_does_not_find_it(client, setting, authenticated) -> None:
    authenticated.account = OTHER_EMPLOYEE

    assert client.get(_path(setting, "internal-comments")).status_code == 404


def test_writing_needs_the_permission_code_that_the_tenant_admin_can_remove(client, setting, authenticated) -> None:
    setting.complaint.assigned_employee_account_id = EMPLOYEE_WITHOUT_CODES.account_id
    authenticated.account = EMPLOYEE_WITHOUT_CODES

    refused = client.post(_path(setting, "internal-comments"), json={"comment_text": "ملاحظة"})

    assert refused.status_code == 403
    assert client.get(_path(setting, "internal-comments")).status_code == 200  # reading needs no code


@pytest.mark.parametrize("comment_text", ["   ", "x" * 2001])
def test_a_blank_or_too_long_comment_is_refused(client, setting, comment_text) -> None:
    response = client.post(_path(setting, "internal-comments"), json={"comment_text": comment_text})

    assert response.status_code == 422
    assert response.json()["error_code"] == "request_invalid"


def test_the_author_edits_then_deletes_within_the_window(client, setting) -> None:
    comment_id = client.post(_path(setting, "internal-comments"), json={"comment_text": "أول"}).json()["internal_comment_id"]
    setting.clock.now = NOW + timedelta(minutes=10)

    revised = client.put(_path(setting, "internal-comments", comment_id), json={"comment_text": "معدل"})
    deleted = client.delete(_path(setting, "internal-comments", comment_id))

    assert revised.status_code == 200
    assert (revised.json()["comment_text"], revised.json()["edited_at"]) == ("معدل", "2026-11-25T09:10:00Z")
    assert deleted.status_code == 204
    assert client.get(_path(setting, "internal-comments")).json() == []


def test_someone_else_or_a_late_change_is_refused(client, setting, authenticated) -> None:
    comment_id = client.post(_path(setting, "internal-comments"), json={"comment_text": "أول"}).json()["internal_comment_id"]

    authenticated.account = TENANT_ADMIN
    not_author = client.put(_path(setting, "internal-comments", comment_id), json={"comment_text": "تعديل المدير"})
    authenticated.account = EMPLOYEE
    setting.clock.now = NOW + timedelta(minutes=16)
    late = client.delete(_path(setting, "internal-comments", comment_id))

    assert (not_author.status_code, not_author.json()["error_code"]) == (403, "internal_comment_change_not_allowed")
    assert (late.status_code, late.json()["error_code"]) == (409, "internal_comment_change_window_closed")
    assert late.json()["details"]["window_minutes"] == "15"


# ---- due date ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("account", [EMPLOYEE, TENANT_ADMIN], ids=["assigned employee", "tenant admin"])
def test_the_assigned_employee_or_the_tenant_admin_sets_and_clears_the_due_date(client, setting, authenticated, account) -> None:
    authenticated.account = account

    set_response = client.put(_path(setting, "due-date"), json={"due_date": "2026-11-30"})
    assert set_response.status_code == 204
    assert (setting.complaint.due_date, setting.complaint.due_date_set_manually) == (date(2026, 11, 30), True)

    cleared = client.put(_path(setting, "due-date"), json={"due_date": None})
    assert cleared.status_code == 204
    assert setting.complaint.due_date is None


def test_a_due_date_before_today_is_refused(client, setting) -> None:
    response = client.put(_path(setting, "due-date"), json={"due_date": "2026-11-24"})

    assert response.status_code == 422
    assert response.json() == {
        "error_code": "complaint_due_date_in_past", "details": {"due_date": "2026-11-24", "tenant_today": "2026-11-25"},
    }


@pytest.mark.parametrize(("account", "status_code"), [
    (CUSTOMER, 403), (OTHER_EMPLOYEE, 404), (EMPLOYEE_WITHOUT_CODES, 403),
], ids=["customer", "employee it is not assigned to", "employee without the code"])
def test_others_cannot_set_the_due_date(client, setting, authenticated, account, status_code) -> None:
    if account is EMPLOYEE_WITHOUT_CODES:
        setting.complaint.assigned_employee_account_id = account.account_id
    authenticated.account = account

    assert client.put(_path(setting, "due-date"), json={"due_date": "2026-11-30"}).status_code == status_code
    assert setting.complaint.due_date is None


# ---- escalation -------------------------------------------------------------------------------------------

def test_the_assigned_employee_escalates_and_the_staff_see_the_record(client, setting, authenticated) -> None:
    created = client.post(_path(setting, "escalations"), json={"escalation_reason": "الزبون يطلب تعويضًا"})
    authenticated.account = TENANT_ADMIN
    listed = client.get(_path(setting, "escalations")).json()

    assert created.status_code == 201
    assert [(item["escalation_reason"], item["escalated_by_display_name"]) for item in listed] == [
        ("الزبون يطلب تعويضًا", "موظف الفوترة"),
    ]
    assert setting.complaint.status is ComplaintStatus.IN_PROGRESS


@pytest.mark.parametrize(("account", "status_code", "error_code"), [
    (TENANT_ADMIN, 403, "complaint_escalation_not_allowed"),
    (CUSTOMER, 403, "account_lacks_permission"),
], ids=["tenant admin", "customer"])
def test_only_the_assigned_employee_escalates(client, setting, authenticated, account, status_code, error_code) -> None:
    authenticated.account = account

    response = client.post(_path(setting, "escalations"), json={"escalation_reason": "سبب"})

    assert (response.status_code, response.json()["error_code"]) == (status_code, error_code)


def test_a_closed_complaint_is_not_escalated_and_the_reason_is_required(client, setting) -> None:
    blank = client.post(_path(setting, "escalations"), json={"escalation_reason": " "})
    too_long = client.post(_path(setting, "escalations"), json={"escalation_reason": "x" * 1001})
    setting.complaint.status = ComplaintStatus.CLOSED
    closed = client.post(_path(setting, "escalations"), json={"escalation_reason": "سبب"})

    assert [blank.status_code, too_long.status_code] == [422, 422]
    assert (closed.status_code, closed.json()["error_code"]) == (409, "complaint_closed_for_escalation")


def test_the_customer_never_reaches_the_escalations(client, setting, authenticated) -> None:
    authenticated.account = CUSTOMER

    assert client.get(_path(setting, "escalations")).status_code == 403
