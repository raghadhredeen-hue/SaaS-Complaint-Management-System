"""S2-06/S2-07: a tenant's layer is trained, measured, written where the AI Microservice reads it, and registered.

Runs on the synthetic North Telecom texts with the token-hashing encoder: no AraBERT download.
"""

import json
from collections import Counter
from pathlib import Path
from uuid import uuid4

import numpy as np
import pytest
import yaml
from message_broker import ActiveDepartmentSnapshot

from ai_microservice.classification.arabert_encoder_loading import shared_text_encoder
from ai_microservice.classification.fine_tuned_arabert_department_classifier import (
    FineTunedArabertDepartmentClassifier,
)
from ai_microservice.classification.tenant_classifier_layer import load_tenant_classifier_layer
from ai_microservice.classification.tenant_classifier_layer_cache import TenantClassifierLayerCache
from ai_microservice.text_preprocessing.arabic_text_normalizer import normalize_arabic_text
from classification_head_training import train_softmax_head
from dataset_preparation import SPLIT_SEED, DatasetProblem, TenantTrainingConfig, prepare_dataset, read_tenant_training_config
from train_arabert_department_classifier import register_layer, train_tenant_layer

CONFIGS = Path(__file__).resolve().parent.parent / "tenant_training_configs"


@pytest.fixture
def north_telecom() -> TenantTrainingConfig:
    config = read_tenant_training_config(CONFIGS / "north-telecom.yaml")
    return TenantTrainingConfig(**{**config.__dict__, "text_encoder": "token-hashing"})


def test_the_split_keeps_every_department_in_both_parts_and_is_always_the_same(north_telecom) -> None:
    first, second = prepare_dataset(north_telecom), prepare_dataset(north_telecom)
    assert first == second
    assert set(first.test.department_indexes) == set(first.training.department_indexes) == {0, 1}
    assert len(first.test.texts) == 24 and len(first.training.texts) == 72


def test_the_split_uses_the_seed_of_the_step_16_spec() -> None:
    assert SPLIT_SEED == 42  # random_state=42, 75/25 within each department


def test_the_head_learns_its_training_texts_instead_of_stopping_early() -> None:
    """South Bank (step 16): with 600 iterations the head fitted 89.3% of its training texts here,
    86.4% with AraBERT, and AraBERT's measured accuracy was 78.4% instead of about 92%."""
    config = read_tenant_training_config(CONFIGS / "south-bank.yaml")
    dataset = prepare_dataset(TenantTrainingConfig(**{**config.__dict__, "text_encoder": "token-hashing"}))
    vectors = shared_text_encoder("token-hashing").encode(dataset.training.texts)
    labels = np.asarray(dataset.training.department_indexes)
    weights, bias = train_softmax_head(vectors, list(labels), len(dataset.department_ids))
    assert ((vectors @ weights + bias).argmax(axis=1) == labels).mean() >= 0.95


def test_a_trained_layer_is_measured_written_and_classifies_new_complaints(north_telecom, tmp_path) -> None:
    layer, folder, result, report = train_tenant_layer(north_telecom, tmp_path / "layers", tmp_path / "reports")

    assert result.accuracy >= 0.9
    assert sum(sum(row) for row in result.confusion_matrix) == result.test_count == 24
    text = report.read_text(encoding="utf-8")
    assert "synthetic" in text and "is not AraBERT" in text and f"`{layer.model_version}`" in text

    loaded = load_tenant_classifier_layer(folder)
    billing_id, support_id = north_telecom.department_id_by_label["billing"], north_telecom.department_id_by_label["technical_support"]
    departments = tuple(
        ActiveDepartmentSnapshot(department_id=department_id, department_name_ar=name, department_name_en=name, department_description="")
        for department_id, name in ((billing_id, "Billing"), (support_id, "Support"))
    )
    classifier = FineTunedArabertDepartmentClassifier(loaded, shared_text_encoder(loaded.encoder_name))
    billing = classifier.score_departments(normalize_arabic_text("خصموا قيمة الفاتورة مرتين وأريد استرجاع المبلغ"), departments)
    support = classifier.score_departments(normalize_arabic_text("الإنترنت مقطوع والراوتر لا يعمل"), departments)
    assert max(billing.confidence_by_department_id, key=billing.confidence_by_department_id.get) == billing_id
    assert max(support.confidence_by_department_id, key=support.confidence_by_department_id.get) == support_id
    assert billing.classifier_model_version == layer.model_version


def test_registering_points_the_tenant_at_its_layer_and_keeps_the_others(north_telecom, tmp_path) -> None:
    registry = tmp_path / "registry.yaml"
    registry.write_text("tenants:\n  south-bank: layers/south-bank\n", encoding="utf-8")
    _, folder, _, _ = train_tenant_layer(north_telecom, tmp_path / "layers", tmp_path / "reports")

    register_layer(registry, "north-telecom", folder)

    assert yaml.safe_load(registry.read_text(encoding="utf-8")) == {
        "tenants": {"north-telecom": "layers/north-telecom", "south-bank": "layers/south-bank"},
    }
    assert TenantClassifierLayerCache(registry).layer_for("north-telecom").tenant_slug == "north-telecom"


def test_a_csv_saved_by_excel_with_a_byte_order_mark_and_windows_line_ends_is_read(tmp_path) -> None:
    dataset = tmp_path / "data.csv"
    rows = "text,department\r\n" + "خصموا الفاتورة مرتين,billing\r\n" * 4 + "الراوتر لا يعمل,support\r\n" * 4
    dataset.write_bytes(b"\xef\xbb\xbf" + rows.encode("utf-8"))  # Excel's «CSV UTF-8»
    config = TenantTrainingConfig("t", "token-hashing", dataset, "synthetic", {"billing": uuid4(), "support": uuid4()}, 0.25)

    prepared = prepare_dataset(config)

    assert len(prepared.training.texts) + len(prepared.test.texts) == 8


BILLING_TEXTS = [
    "خصموا قيمة الفاتورة مرتين", "الفاتورة فيها مبلغ لا أعرفه", "أريد استرجاع المبلغ المخصوم من الفاتورة",
    "رسوم إضافية على فاتورة الشهر", "دفعت الفاتورة وما زالت مستحقة", "خصم مبلغ التجديد بالخطأ",
    "الفاتورة أعلى من الاشتراك", "سددت المبلغ ولم يظهر في الفاتورة",
]
SUPPORT_TEXTS = [
    "الإنترنت مقطوع منذ الصباح", "الراوتر لا يعمل بعد التحديث", "الشبكة ضعيفة في البيت",
    "الإنترنت بطيء كل مساء", "الراوتر يعيد التشغيل وحده", "انقطاع الشبكة كل ساعة",
    "لا يوجد إنترنت رغم أن الراوتر يعمل", "إشارة الشبكة تختفي",
]


def _config_for(tmp_path, rows: str) -> TenantTrainingConfig:
    dataset = tmp_path / "data.csv"
    dataset.write_text(rows, encoding="utf-8")
    return TenantTrainingConfig("t", "token-hashing", dataset, "synthetic", {"billing": uuid4(), "support": uuid4()}, 0.25)


def _rows_with_sources(source_of_index) -> str:
    rows = ["text,department,complaint_type,source"]
    for label, texts in (("billing", BILLING_TEXTS), ("support", SUPPORT_TEXTS)):
        rows += [f"{text},{label},نوع,{source_of_index(index)}" for index, text in enumerate(texts)]
    return "\n".join(rows) + "\n"


def test_each_text_keeps_its_source_through_the_split(tmp_path) -> None:
    config = _config_for(tmp_path, _rows_with_sources(lambda index: "real" if index % 2 else "synthetic"))

    prepared = prepare_dataset(config)

    source_of_text = {
        normalize_arabic_text(text): "real" if index % 2 else "synthetic"
        for texts in (BILLING_TEXTS, SUPPORT_TEXTS) for index, text in enumerate(texts)
    }
    for part in (prepared.training, prepared.test):
        assert len(part.sources) == len(part.texts)
        assert [source_of_text[text] for text in part.texts] == part.sources
    assert prepared.trained_on == "mixed"


@pytest.mark.parametrize(("source", "trained_on"), [("synthetic", "synthetic"), ("real", "labelled complaints")])
def test_one_source_only_names_the_data_plainly(tmp_path, source, trained_on) -> None:
    config = _config_for(tmp_path, _rows_with_sources(lambda index: source))

    assert prepare_dataset(config).trained_on == trained_on


def test_without_a_source_column_every_text_comes_from_what_the_config_says(north_telecom) -> None:
    prepared = prepare_dataset(north_telecom)

    assert set(prepared.training.sources + prepared.test.sources) == {"synthetic"}
    assert prepared.trained_on == "synthetic"


def test_the_report_gives_the_real_and_synthetic_counts_and_the_accuracy_of_each(tmp_path) -> None:
    config = _config_for(tmp_path, _rows_with_sources(lambda index: "real" if index < 3 else "synthetic"))
    prepared = prepare_dataset(config)

    layer, _, result, report = train_tenant_layer(config, tmp_path / "layers", tmp_path / "reports")

    assert layer.trained_on == "mixed"
    test_counts = Counter(prepared.test.sources)
    assert result.test_count_by_source == {"real": test_counts["real"], "synthetic": test_counts["synthetic"]}
    assert set(result.accuracy_by_source) == {"real", "synthetic"}
    for source, count in result.test_count_by_source.items():
        assert (result.accuracy_by_source[source] is None) == (count == 0)
    text = report.read_text(encoding="utf-8")
    assert "Real and synthetic complaints" in text and "Partly synthetic" in text
    training_counts = Counter(prepared.training.sources)
    assert f"| Training texts | {training_counts['real']} | {training_counts['synthetic']} |" in text
    assert f"| Test texts | {test_counts['real']} | {test_counts['synthetic']} |" in text
    assert "| Accuracy in the test |" in text
    content = json.loads(report.with_suffix(".json").read_text(encoding="utf-8"))
    assert content["trained_on"] == "mixed"
    assert content["sources"] == {
        "training": {"real": training_counts["real"], "synthetic": training_counts["synthetic"]},
        "test": result.test_count_by_source,
        "test_accuracy": result.accuracy_by_source,
    }


@pytest.mark.parametrize(("rows", "departments", "message"), [
    ("text,department\nفاتورة,sales\n", {"billing": uuid4(), "support": uuid4()}, "is not a label"),
    ("text,department\n" + "فاتورة,billing\n" * 3 + "انترنت,support\n" * 5, {"billing": uuid4(), "support": uuid4()}, "at least 4"),
    ("text,department\n" + "فاتورة,billing\n" * 5, {"billing": uuid4()}, "two departments"),
    ("text,department,source\nفاتورة,billing,maybe\n", {"billing": uuid4(), "support": uuid4()}, "«maybe» is not a source"),
    ("text,department,source\nفاتورة,billing,\n", {"billing": uuid4(), "support": uuid4()}, "«» is not a source"),
])
def test_a_dataset_that_cannot_be_trained_on_says_what_to_fix(tmp_path, rows, departments, message) -> None:
    dataset = tmp_path / "data.csv"
    dataset.write_text(rows, encoding="utf-8")
    config = TenantTrainingConfig("t", "token-hashing", dataset, "synthetic", departments, 0.25)
    with pytest.raises(DatasetProblem, match=message):
        prepare_dataset(config)
