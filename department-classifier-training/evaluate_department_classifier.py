"""Measures a tenant's layer on the held-out part of its dataset and writes the report (S2-07; the target of S3-06 is 85%).

    python evaluate_department_classifier.py --tenant-config tenant_training_configs/<tenant_slug>.yaml \
        --layer ../ai_microservice/tenant_classifier_layers/<tenant_slug>

The report (`evaluation_reports/<tenant_slug>.md` and `.json`) gives the accuracy, the
precision, recall and F1 of each department, the macro F1, and the confusion matrix, then how
many real and synthetic texts were used and the accuracy on each in the test. It says what data
and which encoder the layer was trained on: a layer trained on synthetic data, or on the
token-hashing encoder, measures the pipeline, not the classifier the tenant will get.
"""

import argparse
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from ai_microservice.classification.arabert_encoder_loading import shared_text_encoder
from ai_microservice.classification.tenant_classifier_layer import TenantClassifierLayer, load_tenant_classifier_layer
from dataset_preparation import MIXED_SOURCES, SOURCES, PreparedDataset, prepare_dataset, read_tenant_training_config

TARGET_ACCURACY = 0.85
REPORTS_DIRECTORY = Path(__file__).parent / "evaluation_reports"


@dataclass(frozen=True)
class DepartmentMeasures:
    label: str
    precision: float
    recall: float
    f1: float
    support: int


@dataclass(frozen=True)
class EvaluationResult:
    accuracy: float
    macro_f1: float
    departments: list[DepartmentMeasures]
    confusion_matrix: list[list[int]]  # rows: true department, columns: predicted
    test_count: int
    test_count_by_source: dict[str, int]  # "real" and "synthetic"
    accuracy_by_source: dict[str, float | None]  # None: no test text of that source


def evaluate_layer(layer: TenantClassifierLayer, dataset: PreparedDataset) -> EvaluationResult:
    encoder = shared_text_encoder(layer.encoder_name)
    predicted = layer.department_probabilities(encoder.encode(dataset.test.texts)).argmax(axis=1)
    actual = np.asarray(dataset.test.department_indexes)
    size = len(dataset.department_labels)
    confusion = np.zeros((size, size), dtype=int)
    for true_index, predicted_index in zip(actual, predicted):
        confusion[true_index, predicted_index] += 1
    measures = []
    for index, label in enumerate(dataset.department_labels):
        true_positive = confusion[index, index]
        precision = true_positive / confusion[:, index].sum() if confusion[:, index].sum() else 0.0
        recall = true_positive / confusion[index, :].sum() if confusion[index, :].sum() else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        measures.append(DepartmentMeasures(label, float(precision), float(recall), float(f1), int(confusion[index, :].sum())))
    sources = np.asarray(dataset.test.sources)
    correct = predicted == actual
    return EvaluationResult(
        accuracy=float(correct.mean()),
        macro_f1=float(np.mean([measure.f1 for measure in measures])),
        departments=measures,
        confusion_matrix=confusion.tolist(),
        test_count=int(len(actual)),
        test_count_by_source={source: int((sources == source).sum()) for source in SOURCES},
        accuracy_by_source={
            source: float(correct[sources == source].mean()) if (sources == source).any() else None for source in SOURCES
        },
    )


def _count_by_source(sources: list[str]) -> dict[str, int]:
    return {source: sources.count(source) for source in SOURCES}


def _percent_or_dash(value: float | None) -> str:
    return "—" if value is None else f"{value:.1%}"


def write_evaluation_report(
    layer: TenantClassifierLayer, dataset: PreparedDataset, result: EvaluationResult, reports_directory: Path = REPORTS_DIRECTORY
) -> Path:
    reports_directory.mkdir(parents=True, exist_ok=True)
    warnings = []
    training_counts = _count_by_source(dataset.training.sources)
    if layer.trained_on == "synthetic":
        warnings.append("Trained and measured on **synthetic** texts, not on the tenant's labelled complaints.")
    if layer.trained_on == MIXED_SOURCES:
        warnings.append(
            f"Partly synthetic: {training_counts['synthetic']} of {len(dataset.training.texts)} training texts are synthetic. "
            "The accuracy on the real complaints is the one that counts."
        )
    if not layer.encoder_name.startswith("arabert:"):
        warnings.append(f"Encoder `{layer.encoder_name}` is not AraBERT: this measures the pipeline, not the AraBERT classifier.")
    lines = [
        f"# Department classifier evaluation: {layer.tenant_slug}",
        "",
        f"- Layer version: `{layer.model_version}`",
        f"- Encoder: `{layer.encoder_name}`",
        f"- Trained on: {layer.trained_on}",
        f"- Texts: {len(dataset.training.texts)} for training, {result.test_count} held out for this test",
        f"- Measured: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        *[f"> {warning}" for warning in warnings],
        "" if warnings else "",
        f"**Accuracy: {result.accuracy:.1%}**. Macro F1: {result.macro_f1:.3f}. "
        + (f"The {TARGET_ACCURACY:.0%} target applies to AraBERT on the tenant's labelled complaints, not to this run."
           if warnings else f"Target {TARGET_ACCURACY:.0%}: {'met' if result.accuracy >= TARGET_ACCURACY else 'not met'}."),
        "",
        "| Department | Precision | Recall | F1 | Test texts |",
        "|---|---|---|---|---|",
        *[f"| {m.label} | {m.precision:.3f} | {m.recall:.3f} | {m.f1:.3f} | {m.support} |" for m in result.departments],
        "",
        "Confusion matrix (rows: true department, columns: predicted):",
        "",
        "| | " + " | ".join(dataset.department_labels) + " |",
        "|---|" + "---|" * len(dataset.department_labels),
        *[f"| {label} | " + " | ".join(str(value) for value in row) + " |"
          for label, row in zip(dataset.department_labels, result.confusion_matrix)],
        "",
        "## Real and synthetic complaints",
        "",
        "| | Real | Synthetic |",
        "|---|---|---|",
        f"| Training texts | {training_counts['real']} | {training_counts['synthetic']} |",
        f"| Test texts | {result.test_count_by_source['real']} | {result.test_count_by_source['synthetic']} |",
        f"| Accuracy in the test | {_percent_or_dash(result.accuracy_by_source['real'])} | "
        f"{_percent_or_dash(result.accuracy_by_source['synthetic'])} |",
        "",
    ]
    report = reports_directory / f"{layer.tenant_slug}.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    (reports_directory / f"{layer.tenant_slug}.json").write_text(json.dumps({
        "tenant_slug": layer.tenant_slug, "model_version": layer.model_version, "encoder_name": layer.encoder_name,
        "trained_on": layer.trained_on, "accuracy": result.accuracy, "macro_f1": result.macro_f1,
        "departments": [m.__dict__ for m in result.departments], "confusion_matrix": result.confusion_matrix,
        "department_labels": list(dataset.department_labels),
        "sources": {
            "training": training_counts, "test": result.test_count_by_source, "test_accuracy": result.accuracy_by_source,
        },
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tenant-config", type=Path, required=True)
    parser.add_argument("--layer", type=Path, required=True, help="the layer folder to measure")
    arguments = parser.parse_args()
    config = read_tenant_training_config(arguments.tenant_config)
    layer = load_tenant_classifier_layer(arguments.layer)
    dataset = prepare_dataset(config)
    result = evaluate_layer(layer, dataset)
    print(f"{config.tenant_slug}: accuracy {result.accuracy:.1%}, report {write_evaluation_report(layer, dataset, result)}")


if __name__ == "__main__":
    main()
