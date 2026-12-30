"""The two features end to end, through the real `create_app()` on real PostgreSQL (TEST_POSTGRESQL_ADMIN_URL).

1. The tenant admin configures the tenant (priority levels, threshold); nobody else can.
2. A customer submits; the analysis request carries that tenant's configuration.
3. The analysis result routes the complaint to one of the tenant's departments.
4. The tenant admin assigns it to the Billing employee, who moves it through the allowed
   transitions to resolution; an employee it is not assigned to cannot even see it.
   The tenant admin delegates priority setting to that employee, who then sets it.
5. The customer and the tenant admin read every status transition, each with their own fields.

The AI Microservice is replaced by a stand-in that answers from the published snapshot,
because the AI package is a separate deployable (its own tests cover the real pipeline).
Two fresh tenants are provisioned for this module; their databases are dropped at the end.

Sprint 5 (complaint handling): steps 1 to 5. The complaint's audit log page and its emails (Sprint 6) return with
their sprint, and so does the CSV export of the form answers.
"""

from decimal import Decimal
from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database

SIGNING_KEY = "end-to-end-signing-key-with-32-characters"
PASSWORD = "journey-password"


class RecordingIntegrationEventPublisher:
    def __init__(self) -> None:
        self.published: list[object] = []

    def publish_integration_event(self, event) -> None:
        self.published.append(event)


class RecordingEmailSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def send_email(self, recipient_address: str, subject: str, html_body: str) -> None:
        self.sent.append((recipient_address, subject))


def _seed_tenant(runtime, entry, departments: list[dict], accounts: list[dict]) -> None:
    from core_service.authentication.account_type import AccountType
    from core_service.authentication.password_hashing import hash_password
    from core_service.repositories.authentication.role_repository import SqlAlchemyRoleRepository
    from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
    from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
    from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
    from core_service.tenant_setup.department_editing import DepartmentEditor
    from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository

    tenant = ResolvedTenant(entry.tenant_id, entry.tenant_slug, entry.database_name, entry.display_name)
    with runtime.unit_of_work_for(tenant) as unit:
        editor = DepartmentEditor(SqlAlchemyDepartmentRepository(unit.session))
        department_ids = {item["name_en"]: editor.define_department(**item).department_id for item in departments}
        repository = SqlAlchemyUserAccountRepository(unit.session)
        default_role_id = SqlAlchemyRoleRepository(unit.session).find_default_role().role_id
        for account in accounts:
            account_type = AccountType(account["account_type"])
            repository.add_user_account(
                UserAccount(
                    uuid4(), account["email"], account["display_name"], account_type,
                    InterfaceLanguage.ARABIC, True, department_ids.get(account.get("department")),
                    role_id=default_role_id if account_type is AccountType.TENANT_EMPLOYEE else None,
                ),
                hash_password(PASSWORD),
            )


@pytest.fixture(scope="module")
def platform(postgresql_test_cluster):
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
    _seed_tenant(
        runtime, north,
        departments=[
            {"name_ar": "الفوترة", "name_en": "Billing", "description": "فاتورة مبلغ دفع"},
            {"name_ar": "الدعم الفني", "name_en": "Technical support", "description": "انترنت شبكة انقطاع"},
        ],
        accounts=[
            {"email": "admin@north.test", "display_name": "مدير الجهة", "account_type": "tenant_admin"},
            {"email": "billing@north.test", "display_name": "موظف الفوترة", "account_type": "tenant_employee", "department": "Billing"},
            {"email": "support@north.test", "display_name": "موظف الدعم", "account_type": "tenant_employee", "department": "Technical support"},
            {"email": "customer@north.test", "display_name": "سارة", "account_type": "customer"},
        ],
    )
    _seed_tenant(runtime, south, departments=[], accounts=[
        {"email": "admin@south.test", "display_name": "South admin", "account_type": "tenant_admin"},
    ])
    publisher, email_sender = RecordingIntegrationEventPublisher(), RecordingEmailSender()
    from core_service.tests.database_fixtures.document_database import in_memory_document_database

    documents = in_memory_document_database()
    application = create_app(settings, integration_event_publisher=publisher, tenant_document_database=documents)
    with TestClient(application) as client:
        yield {
            "client": client, "runtime": runtime, "north": north, "south": south,
            "publisher": publisher, "email_sender": email_sender, "documents": documents,
        }
    runtime.connection_pooler.dispose_every_engine()


def _authenticated_headers(platform, tenant_key: str, email: str) -> dict[str, str]:
    """Logs in through the API and returns the headers of the next requests (token + tenant)."""
    slug = platform[tenant_key].tenant_slug
    response = platform["client"].post(
        "/api/v1/auth/login", json={"email": email, "password": PASSWORD}, headers={"X-Tenant-Slug": slug}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}", "X-Tenant-Slug": slug}


def _answer_like_the_ai_microservice(platform, complaint_created) -> None:
    """Stand-in for the AI step: Billing (from the snapshot) and the level forced by the 'حريق' keyword."""
    from message_broker import AIAnalysisCompleted

    from core_service.ai_analysis_result_consumer_entrypoint import apply_ai_analysis_result_in_its_tenant

    context = complaint_created.analysis_context
    billing = next(item for item in context.active_departments if item.department_name_en == "Billing")
    forced_level = next(level for level in context.priority_levels if "حريق" in level.trigger_keywords)
    apply_ai_analysis_result_in_its_tenant(platform["runtime"], AIAnalysisCompleted(
        tenant_id=complaint_created.tenant_id, complaint_id=complaint_created.complaint_id,
        suggested_department_id=billing.department_id, classification_confidence=0.9, is_unclassified=False,
        priority_level_id=forced_level.priority_level_id, priority_assessment_failed=False,
    ))


def test_complaint_journey_from_submission_to_resolution(platform) -> None:
    client = platform["client"]
    admin = _authenticated_headers(platform, "north", "admin@north.test")
    billing_employee = _authenticated_headers(platform, "north", "billing@north.test")
    support_employee = _authenticated_headers(platform, "north", "support@north.test")
    customer = _authenticated_headers(platform, "north", "customer@north.test")

    # 1. The tenant admin configures the tenant; an employee cannot.
    critical = client.post("/api/v1/priority-levels", headers=admin, json={
        "name_ar": "حرجة", "name_en": "Critical", "minimum_urgency_score": 0.9, "trigger_keywords": ["حريق"],
    })
    assert critical.status_code == 201, critical.text
    assert client.put("/api/v1/ai-analysis-settings", headers=admin, json={"classification_confidence_threshold": 0.7}).status_code == 200
    assert client.post("/api/v1/priority-levels", headers=billing_employee, json={
        "name_ar": "س", "name_en": "S", "minimum_urgency_score": 0.95,
    }).status_code == 403
    assert client.post("/api/v1/departments", headers=billing_employee, json={"name_ar": "س", "name_en": "S"}).status_code == 403

    # 2. The customer submits; the request to the AI Microservice carries this tenant's configuration.
    submitted = client.post("/api/v1/complaints", headers=customer, json={
        "complaint_title": "حريق في عداد الكهرباء", "complaint_description": "الفاتورة خاطئة والعداد احترق",
    })
    assert submitted.status_code == 201, submitted.text
    complaint_id = submitted.json()["complaint_id"]
    [complaint_created] = platform["publisher"].published
    context = complaint_created.analysis_context
    assert {item.department_name_en for item in context.active_departments} == {"Billing", "Technical support"}
    assert context.ai_analysis_settings.classification_confidence_threshold == 0.7
    assert len(context.priority_levels) == 4 and context.priority_levels[0].trigger_keywords == ("حريق",)

    # 3. The analysis result routes it to Billing with the tenant's own Critical level.
    _answer_like_the_ai_microservice(platform, complaint_created)
    staff_view = client.get(f"/api/v1/complaints/{complaint_id}", headers=admin).json()
    levels = {item["name_en"]: item["priority_level_id"] for item in client.get("/api/v1/priority-levels", headers=admin).json()}
    departments = {item["name_en"]: item["department_id"] for item in client.get("/api/v1/departments", headers=admin).json()}
    assert (staff_view["department_id"], staff_view["department_routing_state"]) == (departments["Billing"], "routed_by_ai")
    assert (staff_view["priority_level_id"], staff_view["priority_assignment_state"]) == (levels["Critical"], "assigned_by_ai")

    # 4. Nobody but the admin sees it until it is assigned; then only the assigned employee does.
    assert client.get(f"/api/v1/complaints/{complaint_id}", headers=billing_employee).status_code == 404
    employees = {item["display_name"]: item["account_id"] for item in client.get("/api/v1/employees", headers=admin).json()}
    # The employee cannot even see it yet, so assigning it to themselves answers like a missing complaint.
    assert client.put(f"/api/v1/complaints/{complaint_id}/assignment", headers=billing_employee,
                      json={"assigned_employee_account_id": employees["موظف الفوترة"]}).status_code == 404
    assert client.put(f"/api/v1/complaints/{complaint_id}/assignment", headers=admin,
                      json={"assigned_employee_account_id": employees["موظف الفوترة"]}).status_code == 204
    assert client.get(f"/api/v1/complaints/{complaint_id}", headers=billing_employee).status_code == 200
    assert complaint_id not in {item["complaint_id"] for item in client.get("/api/v1/complaints", headers=support_employee).json()["complaints"]}
    assert client.post(f"/api/v1/complaints/{complaint_id}/status-transitions", headers=support_employee,
                       json={"new_status": "in_progress"}).status_code == 404

    def move(headers, body, path="status-transitions"):
        return client.post(f"/api/v1/complaints/{complaint_id}/{path}", headers=headers, json=body)

    assert move(billing_employee, {"new_status": "in_progress"}).status_code == 201
    assert move(billing_employee, {"new_status": "resolved"}).json()["error_code"] == "complaint_resolution_required_for_resolved_status"
    assert move(billing_employee, {"resolution_summary": "استُبدل العداد وصُححت الفاتورة"}, "resolution").status_code == 201
    assert move(admin, {"new_status": "closed"}).status_code == 201
    assert move(billing_employee, {"new_status": "in_progress"}).json()["error_code"] == "complaint_status_transition_reason_missing"
    assert move(billing_employee, {"new_status": "in_progress", "transition_reason": "الزبون أفاد بتكرار المشكلة"}).status_code == 201
    assert move(billing_employee, {"new_status": "new"}).json()["error_code"] == "complaint_status_transition_not_allowed"
    assert move(customer, {"new_status": "closed"}).status_code == 403

    # The priority is the admin's; once delegated, the assigned employee may set it too.
    def set_priority(headers, level_name):
        return client.put(f"/api/v1/complaints/{complaint_id}/priority-level", headers=headers,
                          json={"priority_level_id": levels[level_name]})

    assert set_priority(billing_employee, "High").status_code == 403
    delegation = client.post("/api/v1/permission-delegations", headers=admin, json={
        "delegate_account_id": employees["موظف الفوترة"], "permission_code": "complaint_priority_level.assign",
    })
    assert delegation.status_code == 201
    assert "complaint_priority_level.assign" in client.get("/api/v1/me", headers=billing_employee).json()["permission_codes"]
    assert set_priority(billing_employee, "High").status_code == 204
    assert client.get(f"/api/v1/complaints/{complaint_id}", headers=admin).json()["priority_assignment_state"] == "assigned_manually"
    assert set_priority(support_employee, "Low").status_code in (403, 404)
    client.delete(f"/api/v1/permission-delegations/{delegation.json()['permission_delegation_id']}", headers=admin)
    assert set_priority(billing_employee, "Low").status_code == 403

    # 5. Every stage is visible: statuses and times to the customer, plus who and why to the admin.
    expected_stages = [(None, "new"), ("new", "in_progress"), ("in_progress", "resolved"), ("resolved", "closed"), ("closed", "in_progress")]
    customer_transitions = client.get(f"/api/v1/complaints/{complaint_id}/status-transitions", headers=customer).json()
    admin_transitions = client.get(f"/api/v1/complaints/{complaint_id}/status-transitions", headers=admin).json()
    assert [(item["previous_status"], item["new_status"]) for item in customer_transitions] == expected_stages
    assert all(set(item) == {"complaint_status_transition_id", "previous_status", "new_status", "changed_at"} for item in customer_transitions)
    assert [(item["previous_status"], item["new_status"]) for item in admin_transitions] == expected_stages
    assert [item["changed_by_display_name"] for item in admin_transitions] == [
        "سارة", "موظف الفوترة", "موظف الفوترة", "مدير الجهة", "موظف الفوترة",
    ]
    assert admin_transitions[-1]["transition_reason"] == "الزبون أفاد بتكرار المشكلة"
    customer_view = client.get(f"/api/v1/complaints/{complaint_id}", headers=customer).json()
    assert (customer_view["status"], customer_view["resolution_summary"]) == ("in_progress", "استُبدل العداد وصُححت الفاتورة")
    assert "department_id" not in customer_view


def test_the_complaint_form_is_kept_in_the_tenant_s_collections_of_the_document_database(platform) -> None:
    """FR-09 through the real application: the form and the answers go to MongoDB (here mongomock), the complaint to
    PostgreSQL, and every reader (the customer, the tenant admin) gets the answers back."""
    from sqlalchemy import inspect

    client = platform["client"]
    admin = _authenticated_headers(platform, "north", "admin@north.test")
    customer = _authenticated_headers(platform, "north", "customer@north.test")
    published = client.put("/api/v1/complaint-form", headers=admin, json={"fields": [
        {"field_type": "text", "label_ar": "رقم الحساب", "label_en": "Account number", "is_required": True},
        {"field_type": "number", "label_ar": "المبلغ", "label_en": "Amount", "is_required": False},
    ]})
    assert published.status_code == 200, published.text
    try:
        form = client.get("/api/v1/complaint-form", headers=customer).json()
        account_key, amount_key = (field["key"] for field in form["fields"])

        submitted = client.post("/api/v1/complaints", headers=customer, json={
            "complaint_title": "خصم من حسابي", "complaint_description": "تم خصم مبلغ دون سبب",
            "form_version_id": form["complaint_form_version_id"], "form_answers": {account_key: "77-1234", amount_key: 1500},
        })
        assert submitted.status_code == 201, submitted.text
        complaint_id = submitted.json()["complaint_id"]

        expected = [{"key": account_key, "label_ar": "رقم الحساب", "label_en": "Account number", "answer": "77-1234"},
                    {"key": amount_key, "label_ar": "المبلغ", "label_en": "Amount", "answer": 1500}]
        for reader in (customer, admin):
            answers = client.get(f"/api/v1/complaints/{complaint_id}/form-answers", headers=reader).json()
            assert [{key: item[key] for key in ("key", "label_ar", "label_en", "answer")} for item in answers] == expected

        collections = platform["documents"].collections_for(platform["north"].tenant_slug)
        assert collections.complaint_form_versions.count_documents({"status": "published"}) == 1
        assert collections.complaint_form_answers.count_documents({}) == 1
        south_form = client.get("/api/v1/complaint-form", headers=_authenticated_headers(platform, "south", "admin@south.test"))
        assert south_form.json()["fields"] == []  # the other tenant's collections are its own
        north_database = platform["runtime"].connection_pooler.tenant_database_url(platform["north"].database_name)
        from sqlalchemy import create_engine

        engine = create_engine(north_database)
        try:
            assert {"form_version_id", "form_answers"}.isdisjoint(c["name"] for c in inspect(engine).get_columns("complaints"))
        finally:
            engine.dispose()
    finally:  # the module's other tests submit without a form: publish an empty form again
        client.put("/api/v1/complaint-form", headers=admin, json={"fields": []})


def test_each_tenant_works_in_its_own_database(platform) -> None:
    client = platform["client"]
    south_admin = _authenticated_headers(platform, "south", "admin@south.test")

    assert client.get("/api/v1/complaints", headers=south_admin).json()["complaints"] == []
    assert client.get("/api/v1/departments", headers=south_admin).json() == []
    sent_to_north = {**south_admin, "X-Tenant-Slug": platform["north"].tenant_slug}
    refused = client.get("/api/v1/complaints", headers=sent_to_north)
    assert (refused.status_code, refused.json()["error_code"]) == (403, "tenant_mismatch")


def test_logging_in_and_confirming_the_stored_authentication(platform) -> None:
    client = platform["client"]
    employee = _authenticated_headers(platform, "north", "billing@north.test")

    me = client.get("/api/v1/me", headers=employee).json()
    wrong = client.post("/api/v1/auth/login", json={"email": "billing@north.test", "password": "wrong"},
                        headers={"X-Tenant-Slug": platform["north"].tenant_slug})
    anonymous = client.get("/api/v1/complaints", headers={"X-Tenant-Slug": platform["north"].tenant_slug})

    assert me["account_type"] == "tenant_employee" and me["department_id"] is not None
    assert "departments.manage" not in me["permission_codes"]
    assert (wrong.status_code, wrong.json()["error_code"]) == (401, "login_refused")
    assert (anonymous.status_code, anonymous.json()["error_code"]) == (401, "authentication_required")


def test_the_threshold_saved_by_the_admin_is_what_new_complaints_carry(platform) -> None:
    client = platform["client"]
    admin = _authenticated_headers(platform, "north", "admin@north.test")
    customer = _authenticated_headers(platform, "north", "customer@north.test")

    client.put("/api/v1/ai-analysis-settings", headers=admin, json={"classification_confidence_threshold": 0.55})
    client.post("/api/v1/complaints", headers=customer, json={"complaint_title": "بطء", "complaint_description": "الانترنت بطيء"})

    assert platform["publisher"].published[-1].analysis_context.ai_analysis_settings.classification_confidence_threshold == 0.55
    assert Decimal("0.55") == Decimal(str(client.get("/api/v1/ai-analysis-settings", headers=admin).json()["classification_confidence_threshold"]))


def test_the_customer_fires_complaints_and_the_tenant_admin_fires_the_organization_profile(platform) -> None:
    """Two event sources, each with its own form: the customer's complaint form and the tenant admin's profile form."""
    client = platform["client"]
    admin = _authenticated_headers(platform, "north", "admin@north.test")
    employee = _authenticated_headers(platform, "north", "billing@north.test")
    customer = _authenticated_headers(platform, "north", "customer@north.test")
    form = {
        "organization_name_ar": "شركة الشمال للاتصالات", "organization_name_en": "North Telecom",
        "contact_email": "care@north.example", "contact_phone_number": "+963 11 222 3333",
        "postal_address": "دمشق", "working_hours": "الأحد إلى الخميس، 8:00 إلى 16:00",
    }

    # The tenant admin never submits a complaint; their event is the organization's profile form.
    assert client.post("/api/v1/complaints", headers=admin, json={"complaint_title": "ع", "complaint_description": "و"}).status_code == 403
    assert client.put("/api/v1/tenant/profile", headers=employee, json=form).status_code == 403
    assert client.put("/api/v1/tenant/profile", headers=customer, json=form).status_code == 403
    saved = client.put("/api/v1/tenant/profile", headers=admin, json=form)
    assert saved.status_code == 200, saved.text

    # Every account of the tenant sees the organization's new name; another tenant keeps its own.
    assert client.get("/api/v1/tenant/profile", headers=customer).json()["organization_name_ar"] == "شركة الشمال للاتصالات"
    south_admin = _authenticated_headers(platform, "south", "admin@south.test")
    assert client.get("/api/v1/tenant/profile", headers=south_admin).json()["organization_name_ar"] != "شركة الشمال للاتصالات"
