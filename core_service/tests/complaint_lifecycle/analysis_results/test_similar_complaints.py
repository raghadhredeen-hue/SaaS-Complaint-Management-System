"""FR-35: the embedding a result carries is stored; the staff see the nearest complaints within their visibility;
the complaints without an embedding can be requested again without touching their analysis."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from message_broker import AIAnalysisCompleted, ComplaintTextEmbeddingRequested

from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import get_complaint_visibility_check
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import get_similar_complaint_lookup
from core_service.complaint_lifecycle.similar_complaint_lookup import SimilarComplaintLookup
from core_service.event_publisher_consumer.ai_analysis_result_application import AiAnalysisResultApplication
from core_service.event_publisher_consumer.complaint_text_embedding_storage import (
    ComplaintTextEmbeddingStorage,
    MissingComplaintTextEmbeddingRequests,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_complaint_text_embedding_repository import (
    InMemoryComplaintTextEmbeddingRepository,
)
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository

EMPLOYEE = account_with(AccountType.TENANT_EMPLOYEE)
TENANT_ADMIN = account_with(AccountType.TENANT_ADMIN)
CUSTOMER = account_with(AccountType.CUSTOMER)
ENCODER = "token-hashing"


class RecordingPublisher:
    def __init__(self) -> None:
        self.published: list[object] = []

    def publish_integration_event(self, event) -> None:
        self.published.append(event)


@pytest.fixture
def embeddings(complaints) -> InMemoryComplaintTextEmbeddingRepository:
    return InMemoryComplaintTextEmbeddingRepository(complaints)


@pytest.fixture
def five_complaints(complaints, embeddings):
    """The billing complaint, two near it (one the employee's), one far, and one of another encoder."""
    billing = complaints.add_complaint(reference_number="C-000001", customer_account_id=CUSTOMER.account_id,
                                       assigned_employee_account_id=EMPLOYEE.account_id)
    near_admin_only = complaints.add_complaint(reference_number="C-000002", complaint_title="خصم مكرر")
    near_employee = complaints.add_complaint(reference_number="C-000003", complaint_title="خصم الفاتورة مرتين",
                                             assigned_employee_account_id=EMPLOYEE.account_id)
    far = complaints.add_complaint(reference_number="C-000004", complaint_title="انقطاع الانترنت")
    other_encoder = complaints.add_complaint(reference_number="C-000005")
    for complaint, values, encoder in [
        (billing, [1.0, 0.0, 0.0], ENCODER), (near_admin_only, [0.95, 0.31, 0.0], ENCODER),
        (near_employee, [0.8, 0.6, 0.0], ENCODER), (far, [0.0, 0.0, 1.0], ENCODER),
        (other_encoder, [1.0, 0.0, 0.0], "arabert:model"),
    ]:
        embeddings.store_complaint_text_embedding(complaint.complaint_id, encoder, values)
    return billing, near_admin_only, near_employee, far


def test_the_embedding_of_an_analysis_result_is_stored_with_its_encoder(complaints, priority_assignment, embeddings) -> None:
    complaint = complaints.add_complaint()
    application = AiAnalysisResultApplication(
        ComplaintDepartmentRouting(complaints, InMemoryDepartmentRepository([]), priority_assignment._domain_event_dispatcher),
        priority_assignment, ComplaintTextEmbeddingStorage(embeddings),
    )
    result = AIAnalysisCompleted(
        tenant_id=uuid4(), complaint_id=complaint.complaint_id, is_unclassified=True,
        priority_level_id=priority_assignment._priority_level_reader.get_fallback_priority_level().priority_level_id,
        priority_assessment_failed=False, complaint_text_embedding=[0.6, 0.8], complaint_text_embedding_encoder=ENCODER,
    )

    application.apply_ai_analysis_result(result)
    application.apply_ai_analysis_result(result)  # re-delivered: still one embedding

    assert embeddings.embeddings == {complaint.complaint_id: (ENCODER, [0.6, 0.8])}


def test_a_result_without_an_embedding_stores_none(complaints, embeddings) -> None:
    complaint = complaints.add_complaint()

    ComplaintTextEmbeddingStorage(embeddings).store_complaint_text_embedding(complaint.complaint_id, None, None)
    ComplaintTextEmbeddingStorage(embeddings).store_complaint_text_embedding(complaint.complaint_id, ENCODER, [0.0, 0.0])

    assert embeddings.embeddings == {}  # an all-zero embedding has no cosine distance to anything


def test_the_tenant_admin_sees_the_three_nearest_of_the_same_encoder(five_complaints, embeddings) -> None:
    billing, near_admin_only, near_employee, far = five_complaints

    answer = SimilarComplaintLookup(embeddings).similar_complaints_for(TENANT_ADMIN, billing.complaint_id)

    assert answer.is_embedding_available is True
    assert [item.reference_number for item in answer.similar_complaints] == ["C-000002", "C-000003", "C-000004"]
    assert answer.similar_complaints[0].similarity == pytest.approx(0.95, abs=0.01)


def test_an_employee_sees_only_the_similar_complaints_assigned_to_them(five_complaints, embeddings) -> None:
    billing, *_ = five_complaints

    answer = SimilarComplaintLookup(embeddings).similar_complaints_for(EMPLOYEE, billing.complaint_id)

    assert [item.reference_number for item in answer.similar_complaints] == ["C-000003"]


def test_a_complaint_without_its_embedding_yet_says_so(complaints, embeddings) -> None:
    complaint = complaints.add_complaint()

    answer = SimilarComplaintLookup(embeddings).similar_complaints_for(TENANT_ADMIN, complaint.complaint_id)

    assert (answer.is_embedding_available, answer.similar_complaints) == (False, [])


def test_the_complaints_without_an_embedding_are_requested_with_their_text_only(complaints, embeddings, five_complaints) -> None:
    missing = complaints.add_complaint(complaint_title="عنوان قديم", complaint_description="وصف قديم")
    tenant = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")
    publisher = RecordingPublisher()

    count = MissingComplaintTextEmbeddingRequests(embeddings, publisher).request_missing_embeddings(tenant)

    assert count == 1
    assert publisher.published == [ComplaintTextEmbeddingRequested(
        tenant_id=tenant.tenant_id, complaint_id=missing.complaint_id,
        complaint_title="عنوان قديم", complaint_description="وصف قديم",
    )]


@pytest.fixture
def authenticated() -> AuthenticatedAccountHolder:
    return AuthenticatedAccountHolder()


@pytest.fixture
def client(authenticated, complaints, embeddings) -> TestClient:
    return TestClient(http_test_application(authenticated, {
        get_similar_complaint_lookup: lambda: SimilarComplaintLookup(embeddings),
        get_complaint_visibility_check: lambda: ComplaintVisibilityCheck(complaints),
    }))


def test_over_http_the_staff_read_the_list_and_the_customer_never(client, authenticated, five_complaints) -> None:
    billing, *_ = five_complaints
    path = f"/api/v1/complaints/{billing.complaint_id}/similar-complaints"

    authenticated.account = TENANT_ADMIN
    body = client.get(path).json()
    authenticated.account = CUSTOMER
    refused = client.get(path)
    authenticated.account = account_with(AccountType.TENANT_EMPLOYEE)
    not_assigned = client.get(path)

    assert body["is_embedding_available"] is True
    assert [(item["reference_number"], item["status"]) for item in body["similar_complaints"]] == [
        ("C-000002", "new"), ("C-000003", "new"), ("C-000004", "new"),
    ]
    assert 0 <= body["similar_complaints"][2]["similarity"] <= 1
    assert (refused.status_code, not_assigned.status_code) == (403, 404)
