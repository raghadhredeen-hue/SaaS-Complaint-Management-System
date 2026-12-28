"""A tenant's labelled complaints, read and split once (S2-06): the same texts and split for training and evaluation.

The dataset is a UTF-8 CSV with the columns `text` and `department`; `department` is one of the
labels the tenant config maps to a department id. An optional `source` column says where each text
comes from: `real` (a labelled complaint) or `synthetic` (written for training); without it, every
text comes from what the config's `trained_on` says. Other columns (such as `complaint_type`) are
not read here. Each text is normalized with the AI Microservice's own `normalize_arabic_text`, as
complaints are when they are classified. The split keeps each department's share in both parts
(stratified), always the same for the same data, and each text keeps its source.
"""

import csv
import random
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import yaml

from ai_microservice.text_preprocessing.arabic_text_normalizer import normalize_arabic_text

SPLIT_SEED = 42  # random_state=42 of the step-16 spec
MINIMUM_EXAMPLES_PER_DEPARTMENT = 4
SOURCES = ("real", "synthetic")
# What the layer was trained on, from the sources of its training texts.
TRAINED_ON_BY_SOURCES = {frozenset({"real"}): "labelled complaints", frozenset({"synthetic"}): "synthetic"}
MIXED_SOURCES = "mixed"


class DatasetProblem(ValueError):
    """The config or the dataset cannot be trained on; the message says what to fix."""


@dataclass(frozen=True)
class TenantTrainingConfig:
    tenant_slug: str
    text_encoder: str
    dataset_path: Path
    trained_on: str  # "synthetic" until the tenant's own labelled complaints exist
    department_id_by_label: dict[str, UUID]
    test_share: float


@dataclass(frozen=True)
class LabelledTexts:
    texts: list[str]  # normalized
    department_indexes: list[int]  # index into `department_ids`
    sources: list[str]  # "real" or "synthetic", one per text


@dataclass(frozen=True)
class PreparedDataset:
    department_labels: tuple[str, ...]
    department_ids: tuple[UUID, ...]
    training: LabelledTexts
    test: LabelledTexts

    @property
    def trained_on(self) -> str:
        """"labelled complaints", "synthetic", or "mixed" when the training texts have both sources."""
        return TRAINED_ON_BY_SOURCES.get(frozenset(self.training.sources), MIXED_SOURCES)


def read_tenant_training_config(path: Path) -> TenantTrainingConfig:
    content = yaml.safe_load(path.read_text(encoding="utf-8"))
    try:
        return TenantTrainingConfig(
            tenant_slug=str(content["tenant_slug"]),
            text_encoder=str(content["text_encoder"]),
            dataset_path=(path.parent / str(content["dataset"])).resolve(),
            trained_on=str(content.get("trained_on", "labelled complaints")),
            department_id_by_label={str(label): UUID(str(value)) for label, value in content["departments"].items()},
            test_share=float(content.get("test_share", 0.25)),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise DatasetProblem(f"{path}: {error}") from error


def prepare_dataset(config: TenantTrainingConfig) -> PreparedDataset:
    labels = tuple(sorted(config.department_id_by_label))
    if len(labels) < 2:
        raise DatasetProblem("A classifier needs at least two departments.")
    texts_by_label: dict[str, list[tuple[str, str]]] = {label: [] for label in labels}  # (text, source)
    source_of_the_config = "synthetic" if config.trained_on == "synthetic" else "real"
    # utf-8-sig: Excel's «CSV UTF-8» starts with a byte order mark, which would otherwise hide the first column.
    with config.dataset_path.open(encoding="utf-8-sig", newline="") as dataset:
        rows = csv.DictReader(dataset)
        has_sources = "source" in (rows.fieldnames or ())
        for line_number, row in enumerate(rows, start=2):
            label = (row.get("department") or "").strip()
            text = normalize_arabic_text(row.get("text") or "")
            source = (row.get("source") or "").strip() if has_sources else source_of_the_config
            if label not in texts_by_label:
                raise DatasetProblem(f"{config.dataset_path.name}:{line_number}: «{label}» is not a label of the config.")
            if source not in SOURCES:
                raise DatasetProblem(f"{config.dataset_path.name}:{line_number}: «{source}» is not a source (real or synthetic).")
            if text:
                texts_by_label[label].append((text, source))
    for label, texts in texts_by_label.items():
        if len(texts) < MINIMUM_EXAMPLES_PER_DEPARTMENT:
            raise DatasetProblem(f"«{label}» has {len(texts)} texts; at least {MINIMUM_EXAMPLES_PER_DEPARTMENT} are needed.")

    shuffle = random.Random(SPLIT_SEED)
    training, test = LabelledTexts([], [], []), LabelledTexts([], [], [])
    for index, label in enumerate(labels):
        texts = sorted(texts_by_label[label])
        shuffle.shuffle(texts)
        test_count = max(1, round(len(texts) * config.test_share))
        for part, chosen in ((test, texts[:test_count]), (training, texts[test_count:])):
            part.texts.extend(text for text, _ in chosen)
            part.sources.extend(source for _, source in chosen)
            part.department_indexes.extend([index] * len(chosen))
    return PreparedDataset(labels, tuple(config.department_id_by_label[label] for label in labels), training, test)
