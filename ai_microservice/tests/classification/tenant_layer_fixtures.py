"""A two-word test encoder and hand-made layers, so the layer tests need neither AraBERT nor training."""

from uuid import UUID, uuid4

import numpy as np
from message_broker import ActiveDepartmentSnapshot

from ai_microservice.classification.tenant_classifier_layer import TenantClassifierLayer

TEST_ENCODER_NAME = "test-keywords"


class KeywordTestEncoder:
    """Two dimensions: how often "فاتوره" and "انترنت" appear."""

    encoder_name = TEST_ENCODER_NAME

    def encode(self, normalized_texts):
        rows = np.array([[text.count("فاتوره"), text.count("انترنت")] for text in normalized_texts], dtype=np.float32)
        lengths = np.linalg.norm(rows, axis=1, keepdims=True)
        return rows / np.where(lengths == 0, 1, lengths)


def department(name_en: str, department_id: UUID | None = None) -> ActiveDepartmentSnapshot:
    return ActiveDepartmentSnapshot(
        department_id=department_id or uuid4(), department_name_ar=name_en, department_name_en=name_en,
        department_description="",
    )


def billing_and_support_layer(tenant_slug: str, billing_id: UUID, support_id: UUID, version: str) -> TenantClassifierLayer:
    """Billing wins on "فاتوره", support on "انترنت"."""
    return TenantClassifierLayer(
        tenant_slug=tenant_slug, encoder_name=TEST_ENCODER_NAME, department_ids=(billing_id, support_id),
        model_version=version, weights=np.array([[6.0, -6.0], [-6.0, 6.0]], dtype=np.float32),
        bias=np.zeros(2, dtype=np.float32), trained_on="hand-made",
    )
