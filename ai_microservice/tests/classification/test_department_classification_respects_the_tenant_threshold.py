"""The classifier only suggests the tenant's own active departments, and the tenant's threshold decides (FR-12)."""

from uuid import uuid4

from message_broker import ActiveDepartmentSnapshot

from ai_microservice.classification.confidence_threshold_decision import decide_department
from ai_microservice.classification.department_description_similarity_classifier import (
    DepartmentDescriptionSimilarityClassifier,
)
from ai_microservice.text_preprocessing.arabic_text_normalizer import normalize_arabic_text

BILLING = ActiveDepartmentSnapshot(
    department_id=uuid4(), department_name_ar="الفوترة", department_name_en="Billing",
    department_description="فاتورة مبلغ دفع رسوم",
)
SUPPORT = ActiveDepartmentSnapshot(
    department_id=uuid4(), department_name_ar="الدعم الفني", department_name_en="Technical support",
    department_description="انترنت انقطاع راوتر شبكة",
)
classifier = DepartmentDescriptionSimilarityClassifier(normalize_arabic_text)


def _scores(text: str):
    return classifier.score_departments(normalize_arabic_text(text), (BILLING, SUPPORT))


def test_clear_complaint_is_routed_to_the_matching_department() -> None:
    decision = decide_department(_scores("وصلتني فاتورة بمبلغ أعلى من المعتاد"), classification_confidence_threshold=0.6)

    assert (decision.suggested_department_id, decision.is_unclassified) == (BILLING.department_id, False)


def test_a_stricter_tenant_threshold_sends_the_same_complaint_to_review() -> None:
    decision = decide_department(_scores("الانترنت مقطوع"), classification_confidence_threshold=0.6)

    assert decision.is_unclassified is True
    assert decision.suggested_department_id is None


def test_complaint_matching_no_department_is_unclassified() -> None:
    decision = decide_department(_scores("موظف الفرع تعامل معي بشكل سيئ"), classification_confidence_threshold=0.1)

    assert decision.is_unclassified is True


def test_a_tenant_without_active_departments_gets_unclassified() -> None:
    scores = classifier.score_departments(normalize_arabic_text("فاتورة"), ())

    assert decide_department(scores, 0.0).is_unclassified is True
