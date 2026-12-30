"""FR-30 over HTTP: upload as multipart, list, download as a file, remove; errors in the one error format."""

from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.authentication_dependencies import get_account_display_name_reader
from core_service.complaint_api.complaint_api_dependencies import get_complaint_attachment_management
from core_service.complaint_api.complaint_attachment import MAXIMUM_COMPLAINT_ATTACHMENTS
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.tests.complaint_api.attachment_file_samples import EXECUTABLE_CONTENT, PDF_CONTENT
from core_service.tests.complaint_api.test_complaint_attachment_management import CUSTOMER, EMPLOYEE, TENANT_ADMIN, Setting
from core_service.tests.http_test_application import AuthenticatedAccountHolder, http_test_application
from core_service.tests.in_memory_repositories.in_memory_account_and_settings_readers import InMemoryAccountDisplayNameReader


@pytest.fixture
def setting() -> Setting:
    return Setting()


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    authenticated = AuthenticatedAccountHolder()
    authenticated.account = CUSTOMER
    return authenticated


@pytest.fixture
def client(setting, authenticated) -> TestClient:
    names = InMemoryAccountDisplayNameReader({
        CUSTOMER.account_id: "زبون الفحص", EMPLOYEE.account_id: "موظف الفوترة", TENANT_ADMIN.account_id: "مدير الجهة",
    })
    return TestClient(http_test_application(authenticated, {
        get_complaint_attachment_management: lambda: setting.management,
        get_account_display_name_reader: lambda: names,
    }))


def _path(setting, *rest) -> str:
    return "/".join([f"/api/v1/complaints/{setting.complaint.complaint_id}/attachments", *map(str, rest)])


def _upload(client, setting, file_name="إيصال الدفع.pdf", content=PDF_CONTENT):
    return client.post(_path(setting), files={"file": (file_name, content, "application/pdf")})


def test_the_rules_come_from_the_server_constants(client) -> None:
    response = client.get("/api/v1/complaint-attachment-rules")
    assert response.json() == {
        "maximum_attachments": MAXIMUM_COMPLAINT_ATTACHMENTS,
        "maximum_size_in_bytes": 10 * 1024 * 1024,
        "allowed_extensions": [".jpg", ".jpeg", ".png", ".pdf", ".docx", ".xlsx"],
    }


def test_a_customer_uploads_a_file_and_downloads_it_under_its_arabic_name(client, setting) -> None:
    created = _upload(client, setting)
    assert created.status_code == 201
    body = created.json()
    assert (body["file_name"], body["file_type"], body["size_in_bytes"]) == ("إيصال الدفع.pdf", "pdf", len(PDF_CONTENT))
    assert (body["uploaded_by_customer"], body["uploaded_by_this_account"], body["uploaded_by_display_name"]) == (
        True, True, None,
    )

    downloaded = client.get(_path(setting, body["complaint_attachment_id"]))
    assert downloaded.status_code == 200
    assert downloaded.content == PDF_CONTENT
    assert downloaded.headers["content-type"] == "application/pdf"
    assert downloaded.headers["content-disposition"] == f"attachment; filename*=UTF-8''{quote('إيصال الدفع.pdf')}"
    assert downloaded.headers["x-content-type-options"] == "nosniff"


def test_the_staff_see_who_attached_each_file(client, setting, authenticated) -> None:
    _upload(client, setting)
    authenticated.account = EMPLOYEE
    _upload(client, setting, file_name="رد.pdf")

    authenticated.account = TENANT_ADMIN
    listed = client.get(_path(setting)).json()
    assert [(item["file_name"], item["uploaded_by_display_name"], item["uploaded_by_this_account"]) for item in listed] == [
        ("إيصال الدفع.pdf", "زبون الفحص", False), ("رد.pdf", "موظف الفوترة", False),
    ]

    authenticated.account = CUSTOMER
    assert [item["file_name"] for item in client.get(_path(setting)).json()] == ["إيصال الدفع.pdf"]


def test_each_refusal_has_its_error_code(client, setting, authenticated) -> None:
    refused = _upload(client, setting, file_name="invoice.pdf", content=EXECUTABLE_CONTENT)
    assert (refused.status_code, refused.json()["error_code"]) == (415, "complaint_attachment_type_not_allowed")

    staff_file = None
    authenticated.account = EMPLOYEE
    staff_file = _upload(client, setting, file_name="note.pdf").json()["complaint_attachment_id"]
    authenticated.account = CUSTOMER
    hidden = client.get(_path(setting, staff_file))
    assert (hidden.status_code, hidden.json()["error_code"]) == (404, "complaint_attachment_not_found")

    authenticated.account = TENANT_ADMIN
    not_theirs = client.delete(_path(setting, staff_file))
    assert (not_theirs.status_code, not_theirs.json()["error_code"]) == (403, "complaint_attachment_removal_not_allowed")

    setting.complaint.status = ComplaintStatus.CLOSED
    closed = _upload(client, setting)
    assert (closed.status_code, closed.json()["error_code"]) == (409, "complaint_closed_for_attachments")


def test_a_full_complaint_and_a_missing_file_field_are_refused(client, setting) -> None:
    for index in range(MAXIMUM_COMPLAINT_ATTACHMENTS):
        assert _upload(client, setting, file_name=f"{index}.pdf").status_code == 201
    full = _upload(client, setting)
    assert (full.status_code, full.json()["error_code"]) == (409, "complaint_attachment_limit_reached")

    missing = client.post(_path(setting))
    assert (missing.status_code, missing.json()["error_code"]) == (422, "request_invalid")


def test_who_attached_a_file_removes_it(client, setting) -> None:
    attachment_id = _upload(client, setting).json()["complaint_attachment_id"]
    assert client.delete(_path(setting, attachment_id)).status_code == 204
    assert client.get(_path(setting)).json() == []
