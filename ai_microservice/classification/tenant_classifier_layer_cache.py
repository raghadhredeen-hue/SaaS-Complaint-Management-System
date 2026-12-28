"""`TenantClassifierLayerCache`: which tenant has its own layer (`tenant_classifier_model_registry.yaml`), loaded once.

The registry maps a tenant slug to its layer folder (relative to the registry's folder, or
absolute). A tenant not in it has no layer. The registry and each layer are read again only
when their file changes, so a newly trained layer is taken without restarting the service,
and re-training one tenant touches no other tenant.
"""

import os
from collections.abc import Callable
from pathlib import Path

import yaml

from ai_microservice.classification.tenant_classifier_layer import (
    LAYER_DESCRIPTION_FILE_NAME,
    TenantClassifierLayer,
    load_tenant_classifier_layer,
)

DEFAULT_REGISTRY_PATH = Path(__file__).resolve().parents[1] / "tenant_classifier_model_registry.yaml"


def registry_path_from_environment() -> Path:
    return Path(os.environ.get("TENANT_CLASSIFIER_MODEL_REGISTRY", DEFAULT_REGISTRY_PATH))


class TenantClassifierLayerCache:
    def __init__(
        self,
        registry_path: Path,
        load_layer: Callable[[Path], TenantClassifierLayer] = load_tenant_classifier_layer,
    ) -> None:
        self._registry_path = registry_path
        self._load_layer = load_layer
        self._registry: tuple[float, dict[str, Path]] | None = None
        self._layers: dict[Path, tuple[float, TenantClassifierLayer]] = {}

    def layer_for(self, tenant_slug: str) -> TenantClassifierLayer | None:
        folder = self._layer_folders().get(tenant_slug)
        if folder is None:
            return None
        modified = (folder / LAYER_DESCRIPTION_FILE_NAME).stat().st_mtime
        cached = self._layers.get(folder)
        if cached is None or cached[0] != modified:
            cached = (modified, self._load_layer(folder))
            self._layers[folder] = cached
        return cached[1]

    def _layer_folders(self) -> dict[str, Path]:
        if not self._registry_path.exists():
            return {}
        modified = self._registry_path.stat().st_mtime
        if self._registry is None or self._registry[0] != modified:
            content = yaml.safe_load(self._registry_path.read_text(encoding="utf-8")) or {}
            folders = {
                # A registry written on Windows has `\` in its paths; the service reads it on Linux.
                str(slug): (self._registry_path.parent / str(folder).replace("\\", "/")).resolve()
                for slug, folder in (content.get("tenants") or {}).items()
            }
            self._registry = (modified, folders)
        return self._registry[1]
