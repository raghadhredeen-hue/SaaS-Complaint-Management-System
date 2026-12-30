"""Isolation between tenants, through the real `create_app()` on real PostgreSQL (ADR-001, ADR-002; step 21).

North's customer submits a complaint, with an attachment and the admin's internal comment.
Then every account of South tries to reach it, by every route a complaint has:
- with South's own tenant, the complaint does not exist for them (404), and nothing is changed;
- with North's tenant and South's token, every request is refused before it reaches a database (403);
- South's lists never count it;
- an AI result that names South with North's complaint changes nothing in either tenant.

Sprint 5 (complaint handling): the routes of Sprints 1 to 5. Ratings, the report, the export and the audit log
(Sprint 6) join these checks with their sprint.
"""

from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database

SIGNING_KEY = "isolation-test-signing-key-with-32-characters"
PASSWORD = "isolation-password"
PDF_CONTENT = b"%PDF-1.4\n%isolation test\n"


class _RecordingIntegrationEventPublisher:
    def __init__(self) -> None:
        self.published: list[object] = []

    def publish_integration_event(self, event) -> None:
        self.published.append(event)


def _add_accounts(runtime, entry) -> dict[str, str]:
    """An admin, an employee and a customer; returns their emails by role."""
    from core_service.authentication.account_type import AccountType
    from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
    from core_service.tests.database_fixtures.tenant_test_data import add_test_account

    tenant = ResolvedTenant(entry.tenant_id, entry.tenant_slug, entry.database_name, entry.display_name)
    with runtime.unit_of_work_for(tenant) as unit:
        return {
            role: add_test_account(unit.session, account_type, role, PASSWORD).email
            for role, account_type in (
                ("admin", AccountType.TENANT_ADMIN),
                ("employee", AccountType.TENANT_EMPLOYEE),
                ("customer", AccountType.CUSTOMER),
            )
        }


@pytest.fixture(scope="module")
def tenants(postgresql_test_cluster):
    from fastapi.testclient import TestClient

    from core_service.application_factory import create_app
    from core_service.application_settings import ApplicationSettings
    from core_service.background_process_runtime import BackgroundProcessRuntime
    from core_service.tests.database_fixtures.isolated_tenant_databases import provision_test_tenants

    north, south = provision_test_tenants(postgresql_test_cluster, 2)
    settings = ApplicationSettings(
        directory_database_url=postgresql_test_cluster.directory_database_url,
        tenant_database_url_template=postgresql_test_cluster.tenant_database_url_template,
        access_token_signing_key=SIGNING_KEY,
    )
    runtime = BackgroundProcessRuntime.from_settings(settings)
    emails = {"north": _add_accounts(runtime, north), "south": _add_accounts(runtime, south)}
    publisher = _RecordingIntegrationEventPublisher()
    from core_service.tests.database_fixtures.document_database import in_memory_document_database

    application = create_app(
        settings, integration_event_publisher=publisher, tenant_document_database=in_memory_document_database()
    )
    with TestClient(application) as client:
        def headers(tenant_key: str, role: str) -> dict[str, str]:
            slug = {"north": north, "south": south}[tenant_key].tenant_slug
            response = client.post("/api/v1/auth/login", json={"email": emails[tenant_key][role], "password": PASSWORD},
                                   headers={"X-Tenant-Slug": slug})
            assert response.status_code == 200, response.text
            return {"Authorization": f"Bearer {response.json()['access_token']}", "X-Tenant-Slug": slug}

        customer, admin = headers("north", "customer"), headers("north", "admin")
        submitted = client.post("/api/v1/complaints", headers=customer, json={
            "complaint_title": "عنوان شكوى الشمال", "complaint_description": "وصف لا يراه أحد من الجنوب",
        })
        assert submitted.status_code == 201, submitted.text
        complaint_id = submitted.json()["complaint_id"]
        attachment = client.post(f"/api/v1/complaints/{complaint_id}/attachments", headers=customer,
                                 files={"file": ("إيصال.pdf", PDF_CONTENT, "application/pdf")})
        assert attachment.status_code == 201, attachment.text
        comment = client.post(f"/api/v1/complaints/{complaint_id}/internal-comments", headers=admin,
                              json={"comment_text": "تعليق داخلي للشمال"})
        assert comment.status_code == 201, comment.text
        yield {
            "client": client, "runtime": runtime, "north": north, "south": south, "headers": headers,
            "complaint_id": complaint_id, "reference_number": submitted.json()["reference_number"],
            "attachment_id": attachment.json()["complaint_attachment_id"],
            "comment_id": comment.json()["internal_comment_id"], "publisher": publisher,
        }
    runtime.connection_pooler.dispose_every_engine()


def _reads(tenants) -> list[str]:
    base = f"/api/v1/complaints/{tenants['complaint_id']}"
    return [
        base, f"{base}/status-transitions", f"{base}/form-answers", f"{base}/attachments",
        f"{base}/attachments/{tenants['attachment_id']}", f"{base}/internal-comments", f"{base}/escalations",
        f"{base}/similar-complaints",
    ]


def _writes(tenants) -> list[tuple[str, str, dict | None]]:
    base = f"/api/v1/complaints/{tenants['complaint_id']}"
    return [
        ("post", f"{base}/status-transitions", {"new_status": "in_progress"}),
        ("post", f"{base}/resolution", {"resolution_summary": "حُلّت من الجنوب"}),
        ("put", f"{base}/assignment", {"assigned_employee_account_id": str(uuid4())}),
        ("put", f"{base}/department", {"department_id": str(uuid4())}),
        ("put", f"{base}/priority-level", {"priority_level_id": str(uuid4())}),
        ("put", f"{base}/due-date", {"due_date": "2030-01-01"}),
        ("post", f"{base}/internal-comments", {"comment_text": "تعليق من الجنوب"}),
        ("put", f"{base}/internal-comments/{tenants['comment_id']}", {"comment_text": "تعديل من الجنوب"}),
        ("delete", f"{base}/internal-comments/{tenants['comment_id']}", None),
        ("post", f"{base}/escalations", {"escalation_reason": "تصعيد من الجنوب"}),
        ("delete", f"{base}/attachments/{tenants['attachment_id']}", None),
    ]


def _request(tenants, method: str, path: str, headers: dict, body: dict | None = None):
    return tenants["client"].request(method, path, headers=headers, json=body)


def _assert_north_is_unchanged(tenants) -> None:
    north_admin = tenants["headers"]("north", "admin")
    base = f"/api/v1/complaints/{tenants['complaint_id']}"

    complaint = _request(tenants, "get", base, north_admin).json()
    assert (complaint["status"], complaint["department_id"], complaint["assigned_employee_account_id"]) == ("new", None, None)
    assert (complaint["resolution_summary"], complaint["due_date"]) == (None, None)
    assert [item["comment_text"] for item in _request(tenants, "get", f"{base}/internal-comments", north_admin).json()] == [
        "تعليق داخلي للشمال"
    ]
    assert len(_request(tenants, "get", f"{base}/attachments", north_admin).json()) == 1
    assert _request(tenants, "get", f"{base}/escalations", north_admin).json() == []
    assert len(_request(tenants, "get", f"{base}/status-transitions", north_admin).json()) == 1


@pytest.mark.parametrize("role", ["admin", "employee", "customer"])
def test_with_its_own_tenant_another_tenants_complaint_does_not_exist(tenants, role) -> None:
    south = tenants["headers"]("south", role)

    for path in _reads(tenants):
        response = _request(tenants, "get", path, south)
        # The admin may do everything, so only the complaint's absence can stop it; the others
        # may also be stopped by a missing permission first. Either way nothing of North comes back.
        expected = {404} if role == "admin" else {403, 404}
        assert response.status_code in expected, (path, response.status_code, response.text)
        assert "الشمال" not in response.text and tenants["reference_number"] not in response.text

    for method, path, body in _writes(tenants):
        response = _request(tenants, method, path, south, body)
        assert response.status_code in ({404} if role == "admin" else {403, 404}), (method, path, response.status_code)

    _assert_north_is_unchanged(tenants)


def test_a_token_of_one_tenant_sent_to_another_is_refused_on_every_route(tenants) -> None:
    for role in ("admin", "employee", "customer"):
        south_token_to_north = {**tenants["headers"]("south", role), "X-Tenant-Slug": tenants["north"].tenant_slug}
        paths = [*_reads(tenants), "/api/v1/complaints"]
        for path in paths:
            response = _request(tenants, "get", path, south_token_to_north)
            assert (response.status_code, response.json()["error_code"]) == (403, "tenant_mismatch"), path
        for method, path, body in _writes(tenants):
            response = _request(tenants, method, path, south_token_to_north, body)
            assert (response.status_code, response.json()["error_code"]) == (403, "tenant_mismatch"), (method, path)

    _assert_north_is_unchanged(tenants)


def test_the_list_of_another_tenant_never_counts_it(tenants) -> None:
    south_admin = tenants["headers"]("south", "admin")

    listing = _request(tenants, "get", "/api/v1/complaints", south_admin).json()
    assert (listing["complaints"], listing["total_count"]) == ([], 0)


def test_an_ai_result_naming_another_tenant_changes_nothing(tenants) -> None:
    """The result consumer opens the database of the tenant the message names: North's complaint is not there."""
    from message_broker import AIAnalysisCompleted

    from core_service.ai_analysis_result_consumer_entrypoint import apply_ai_analysis_result_in_its_tenant
    from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintNotFound

    [complaint_created] = [
        event for event in tenants["publisher"].published if str(getattr(event, "complaint_id", "")) == tenants["complaint_id"]
    ]
    with pytest.raises(ComplaintNotFound):
        apply_ai_analysis_result_in_its_tenant(tenants["runtime"], AIAnalysisCompleted(
            tenant_id=tenants["south"].tenant_id, complaint_id=complaint_created.complaint_id,
            suggested_department_id=None, classification_confidence=0.9, is_unclassified=True,
            priority_level_id=complaint_created.analysis_context.priority_levels[0].priority_level_id,
            priority_assessment_failed=False,
        ))

    complaint = _request(tenants, "get", f"/api/v1/complaints/{tenants['complaint_id']}", tenants["headers"]("north", "admin")).json()
    assert (complaint["department_routing_state"], complaint["priority_assignment_state"]) == ("awaiting_analysis", "awaiting_analysis")
