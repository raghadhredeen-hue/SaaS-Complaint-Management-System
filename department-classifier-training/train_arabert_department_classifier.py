"""Trains one tenant's department classifier layer, measures it, and can register it (S2-06, S2-07, ADR-006).

    python train_arabert_department_classifier.py --tenant-config tenant_training_configs/<tenant_slug>.yaml
        [--text-encoder token-hashing]          # without the AraBERT download (checks the pipeline only)
        [--layers-directory ../ai_microservice/tenant_classifier_layers]
        [--register-in ../ai_microservice/tenant_classifier_model_registry.yaml]

The same commands for every tenant. The shared encoder (the config's `text_encoder`, AraBERT by
default) stays frozen; only the tenant's small head is trained (`classification_head_training.py`).
The layer is written to `<layers directory>/<tenant_slug>/`, then measured on the held-out texts
(`evaluate_department_classifier.py`). With `--register-in`, the tenant is pointed at the new
layer in the AI Microservice's registry; the service takes it at the next complaint, no restart.
"""

import argparse
import os
from datetime import UTC, datetime
from pathlib import Path

import yaml

from ai_microservice.classification.arabert_encoder_loading import shared_text_encoder
from ai_microservice.classification.tenant_classifier_layer import TenantClassifierLayer
from classification_head_training import train_softmax_head
from dataset_preparation import TenantTrainingConfig, prepare_dataset, read_tenant_training_config
from evaluate_department_classifier import EvaluationResult, evaluate_layer, write_evaluation_report

DEFAULT_LAYERS_DIRECTORY = Path(__file__).resolve().parent.parent / "ai_microservice" / "tenant_classifier_layers"


def train_tenant_layer(
    config: TenantTrainingConfig, layers_directory: Path, reports_directory: Path | None = None
) -> tuple[TenantClassifierLayer, Path, EvaluationResult, Path]:
    """(the layer, its folder, its measures, its report)."""
    dataset = prepare_dataset(config)
    encoder = shared_text_encoder(config.text_encoder)
    weights, bias = train_softmax_head(
        encoder.encode(dataset.training.texts), dataset.training.department_indexes, len(dataset.department_ids)
    )
    encoder_short_name = config.text_encoder.removeprefix("arabert:").rsplit("/", 1)[-1]
    layer = TenantClassifierLayer(
        tenant_slug=config.tenant_slug,
        encoder_name=encoder.encoder_name,
        department_ids=dataset.department_ids,
        model_version=f"{config.tenant_slug}-{encoder_short_name}-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}",
        weights=weights,
        bias=bias,
        trained_on=dataset.trained_on,  # from the texts' sources (the config's `trained_on` without a source column)
    )
    folder = layers_directory / config.tenant_slug
    layer.save(folder)
    result = evaluate_layer(layer, dataset)
    report = write_evaluation_report(layer, dataset, result, *(() if reports_directory is None else (reports_directory,)))
    return layer, folder, result, report


def register_layer(registry_path: Path, tenant_slug: str, layer_folder: Path) -> None:
    """Points the tenant at its layer; the other tenants' lines stay. The file is rewritten (its comments are not kept)."""
    content = (yaml.safe_load(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else None) or {}
    tenants = dict(content.get("tenants") or {})
    tenants[tenant_slug] = os.path.relpath(layer_folder.resolve(), registry_path.resolve().parent)
    registry_path.write_text(yaml.safe_dump({"tenants": tenants}, allow_unicode=True, sort_keys=True), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tenant-config", type=Path, required=True)
    parser.add_argument("--text-encoder", help="replaces the config's encoder (token-hashing: no download)")
    parser.add_argument("--layers-directory", type=Path, default=DEFAULT_LAYERS_DIRECTORY)
    parser.add_argument("--register-in", type=Path, help="the AI Microservice registry to point the tenant at the layer")
    arguments = parser.parse_args()
    config = read_tenant_training_config(arguments.tenant_config)
    if arguments.text_encoder:
        config = TenantTrainingConfig(**{**config.__dict__, "text_encoder": arguments.text_encoder})
    layer, folder, result, report = train_tenant_layer(config, arguments.layers_directory)
    if arguments.register_in:
        register_layer(arguments.register_in, config.tenant_slug, folder)
    print(f"{layer.model_version}: accuracy {result.accuracy:.1%} on {result.test_count} held-out texts")
    print(f"layer: {folder}\nreport: {report}")


if __name__ == "__main__":
    main()
