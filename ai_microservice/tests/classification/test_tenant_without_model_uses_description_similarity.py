"""D9: a tenant without a usable layer is classified by its departments' descriptions, never left unanalysed."""

import logging

import pytest

from ai_microservice.classification.department_description_similarity_classifier import (
    DepartmentDescriptionSimilarityClassifier,
)
from ai_microservice.classification.tenant_classifier_layer_cache import TenantClassifierLayerCache
from ai_microservice.classification.tenant_classifier_selection import TenantClassifierSelection
from ai_microservice.text_preprocessing.arabic_text_normalizer import normalize_arabic_text
from ai_microservice.tests.classification.tenant_layer_fixtures import KeywordTestEncoder, billing_and_support_layer, department

BILLING, SUPPORT = department("Billing"), department("Technical support")


@pytest.fixture
def similarity() -> DepartmentDescriptionSimilarityClassifier:
    return DepartmentDescriptionSimilarityClassifier(normalize_arabic_text)


def _selection(registry_path, similarity) -> TenantClassifierSelection:
    return TenantClassifierSelection(TenantClassifierLayerCache(registry_path), similarity, lambda _name: KeywordTestEncoder())


def test_a_tenant_absent_from_the_registry_or_with_no_registry_uses_the_descriptions(tmp_path, similarity) -> None:
    registry = tmp_path / "registry.yaml"
    registry.write_text("tenants: {}\n", encoding="utf-8")
    assert _selection(registry, similarity).classifier_for("south-bank", (BILLING,)) is similarity
    assert _selection(tmp_path / "missing.yaml", similarity).classifier_for("south-bank", (BILLING,)) is similarity


def test_a_layer_that_cannot_be_loaded_falls_back_and_says_why(tmp_path, similarity, caplog) -> None:
    registry = tmp_path / "registry.yaml"
    registry.write_text("tenants:\n  north-telecom: layers/missing\n", encoding="utf-8")
    with caplog.at_level(logging.ERROR):
        assert _selection(registry, similarity).classifier_for("north-telecom", (BILLING,)) is similarity
    assert "north-telecom" in caplog.text


def test_a_layer_that_knows_none_of_the_active_departments_falls_back(tmp_path, similarity, caplog) -> None:
    billing_and_support_layer("north-telecom", department("Old billing").department_id,
                              department("Old support").department_id, "v1").save(tmp_path / "layers" / "north-telecom")
    registry = tmp_path / "registry.yaml"
    registry.write_text("tenants:\n  north-telecom: layers/north-telecom\n", encoding="utf-8")
    with caplog.at_level(logging.WARNING):
        assert _selection(registry, similarity).classifier_for("north-telecom", (BILLING, SUPPORT)) is similarity
    assert "knows none of its active departments" in caplog.text


def test_a_layer_trained_on_another_encoder_is_not_used(tmp_path, similarity) -> None:
    layer = billing_and_support_layer("north-telecom", BILLING.department_id, SUPPORT.department_id, "v1")
    layer.save(tmp_path / "layers" / "north-telecom")
    registry = tmp_path / "registry.yaml"
    registry.write_text("tenants:\n  north-telecom: layers/north-telecom\n", encoding="utf-8")

    class OtherEncoder(KeywordTestEncoder):
        encoder_name = "token-hashing"

    selection = TenantClassifierSelection(TenantClassifierLayerCache(registry), similarity, lambda _name: OtherEncoder())
    assert selection.classifier_for("north-telecom", (BILLING, SUPPORT)) is similarity
