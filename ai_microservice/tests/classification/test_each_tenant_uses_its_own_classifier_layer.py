"""D9: one shared encoder, one small layer per tenant; each complaint is scored by its own tenant's layer."""

from pathlib import Path

import pytest

from ai_microservice.classification.fine_tuned_arabert_department_classifier import (
    FineTunedArabertDepartmentClassifier,
)
from ai_microservice.classification.tenant_classifier_layer_cache import TenantClassifierLayerCache
from ai_microservice.classification.tenant_classifier_selection import TenantClassifierSelection
from ai_microservice.tests.classification.tenant_layer_fixtures import KeywordTestEncoder, billing_and_support_layer, department

NORTH_BILLING, NORTH_SUPPORT = department("Billing"), department("Technical support")
SOUTH_BILLING, SOUTH_SUPPORT = department("Cards"), department("Online banking")


class NeverUsedClassifier:
    def score_departments(self, *_):
        raise AssertionError("a tenant with a layer must not fall back")


@pytest.fixture
def registry(tmp_path) -> Path:
    for slug, (billing, support) in {
        "north-telecom": (NORTH_BILLING, NORTH_SUPPORT), "south-bank": (SOUTH_BILLING, SOUTH_SUPPORT),
    }.items():
        billing_and_support_layer(slug, billing.department_id, support.department_id, f"{slug}-layer-1").save(
            tmp_path / "layers" / slug
        )
    path = tmp_path / "registry.yaml"
    path.write_text("tenants:\n  north-telecom: layers/north-telecom\n  south-bank: layers/south-bank\n", encoding="utf-8")
    return path


def _selection(registry, encoders: list[str] | None = None) -> TenantClassifierSelection:
    def encoder_for(name: str):
        if encoders is not None:
            encoders.append(name)
        return KeywordTestEncoder()

    return TenantClassifierSelection(TenantClassifierLayerCache(registry), NeverUsedClassifier(), encoder_for)


def test_each_tenant_scores_its_own_departments_with_its_own_layer(registry) -> None:
    selection = _selection(registry)
    north = selection.classifier_for("north-telecom", (NORTH_BILLING, NORTH_SUPPORT))
    south = selection.classifier_for("south-bank", (SOUTH_BILLING, SOUTH_SUPPORT))

    north_scores = north.score_departments("الفاتوره فاتوره مكرره", (NORTH_BILLING, NORTH_SUPPORT))
    south_scores = south.score_departments("انقطع الانترنت", (SOUTH_BILLING, SOUTH_SUPPORT))

    assert isinstance(north, FineTunedArabertDepartmentClassifier)
    assert max(north_scores.confidence_by_department_id, key=north_scores.confidence_by_department_id.get) == NORTH_BILLING.department_id
    assert max(south_scores.confidence_by_department_id, key=south_scores.confidence_by_department_id.get) == SOUTH_SUPPORT.department_id
    assert (north_scores.classifier_model_version, south_scores.classifier_model_version) == (
        "north-telecom-layer-1", "south-bank-layer-1",
    )
    assert sum(north_scores.confidence_by_department_id.values()) == pytest.approx(1.0)


def test_only_the_active_departments_are_scored_and_share_the_whole(registry) -> None:
    newly_added = department("Sales")
    classifier = _selection(registry).classifier_for("north-telecom", (NORTH_BILLING, newly_added))

    scores = classifier.score_departments("انقطع الانترنت", (NORTH_BILLING, newly_added))

    assert set(scores.confidence_by_department_id) == {NORTH_BILLING.department_id, newly_added.department_id}
    assert scores.confidence_by_department_id[NORTH_BILLING.department_id] == pytest.approx(1.0)
    assert scores.confidence_by_department_id[newly_added.department_id] == 0.0


def test_the_layer_is_loaded_once_and_again_when_re_trained(registry, tmp_path) -> None:
    loads: list[Path] = []
    from ai_microservice.classification.tenant_classifier_layer import load_tenant_classifier_layer

    def counting_load(folder):
        loads.append(folder)
        return load_tenant_classifier_layer(folder)

    cache = TenantClassifierLayerCache(registry, counting_load)
    cache.layer_for("north-telecom")
    cache.layer_for("north-telecom")
    assert len(loads) == 1

    import os
    description = tmp_path / "layers" / "north-telecom" / "layer.json"
    os.utime(description, (description.stat().st_atime, description.stat().st_mtime + 10))
    cache.layer_for("north-telecom")
    assert len(loads) == 2


def test_a_registry_written_on_windows_finds_its_layers(registry) -> None:
    """Trained on Windows (`--register-in`), read by the AI Microservice's Linux container (step 16)."""
    registry.write_text("tenants:\n  south-bank: layers\\south-bank\n", encoding="utf-8")

    layer = TenantClassifierLayerCache(registry).layer_for("south-bank")

    assert layer is not None and layer.department_ids == (SOUTH_BILLING.department_id, SOUTH_SUPPORT.department_id)
