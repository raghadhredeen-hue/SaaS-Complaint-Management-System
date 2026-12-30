"""`TenantClassifierLayer`: one tenant's small classification head on top of the shared encoder (ADR-006, D9).

A layer is a folder with two files, written by `department-classifier-training`:
- `layer.json`: the tenant, the encoder it was trained on, its departments (in the order of
  the head's outputs), its version, and what it was trained on;
- `head.npz`: the head's `weights` (encoder size × departments) and `bias`, read without pickle.

The head turns the encoder's vector into one probability per department (softmax).
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

import numpy as np

LAYER_DESCRIPTION_FILE_NAME = "layer.json"
LAYER_HEAD_FILE_NAME = "head.npz"


@dataclass(frozen=True)
class TenantClassifierLayer:
    tenant_slug: str
    encoder_name: str
    department_ids: tuple[UUID, ...]  # the head's outputs, in order
    model_version: str  # stored with every result it gives (FR-12), so a re-trained layer is told apart
    weights: np.ndarray = field(repr=False)
    bias: np.ndarray = field(repr=False)
    trained_on: str = ""  # what data: "synthetic" until the tenant's labelled complaints exist

    def department_probabilities(self, encoded_texts: np.ndarray) -> np.ndarray:
        logits = encoded_texts @ self.weights + self.bias
        logits -= logits.max(axis=1, keepdims=True)
        exponentials = np.exp(logits)
        return exponentials / exponentials.sum(axis=1, keepdims=True)

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        np.savez(folder / LAYER_HEAD_FILE_NAME, weights=self.weights, bias=self.bias)
        (folder / LAYER_DESCRIPTION_FILE_NAME).write_text(json.dumps({
            "tenant_slug": self.tenant_slug,
            "encoder_name": self.encoder_name,
            "department_ids": [str(department_id) for department_id in self.department_ids],
            "model_version": self.model_version,
            "trained_on": self.trained_on,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_tenant_classifier_layer(folder: Path) -> TenantClassifierLayer:
    description = json.loads((folder / LAYER_DESCRIPTION_FILE_NAME).read_text(encoding="utf-8"))
    with np.load(folder / LAYER_HEAD_FILE_NAME, allow_pickle=False) as head:
        weights, bias = head["weights"], head["bias"]
    department_ids = tuple(UUID(value) for value in description["department_ids"])
    if weights.shape[1] != len(department_ids) or bias.shape != (len(department_ids),):
        raise ValueError(f"The head in {folder} does not match its {len(department_ids)} departments.")
    return TenantClassifierLayer(
        tenant_slug=description["tenant_slug"],
        encoder_name=description["encoder_name"],
        department_ids=department_ids,
        model_version=description["model_version"],
        weights=weights,
        bias=bias,
        trained_on=description.get("trained_on", ""),
    )
