"""`TenantClassifierSelection`: each complaint is scored by its tenant's own layer, if it has one (D9, FR-12).

A tenant with no layer, a layer that cannot be loaded, or a layer that knows none of the
tenant's active departments (they were replaced since it was trained) is classified by the
similarity with its departments' descriptions, which needs no training. The reason is logged:
a complaint is never left unanalysed because of a layer.
"""

import logging
from collections.abc import Callable

from message_broker import ActiveDepartmentSnapshot

from ai_microservice.classification.arabert_encoder_loading import TextEncoder, shared_text_encoder
from ai_microservice.classification.department_classifier_protocol import DepartmentClassifier
from ai_microservice.classification.fine_tuned_arabert_department_classifier import (
    FineTunedArabertDepartmentClassifier,
)
from ai_microservice.classification.tenant_classifier_layer_cache import TenantClassifierLayerCache

logger = logging.getLogger(__name__)


class TenantClassifierSelection:
    def __init__(
        self,
        layer_cache: TenantClassifierLayerCache,
        classifier_without_layer: DepartmentClassifier,
        encoder_for: Callable[[str], TextEncoder] = shared_text_encoder,
    ) -> None:
        self._layer_cache = layer_cache
        self._classifier_without_layer = classifier_without_layer
        self._encoder_for = encoder_for

    def classifier_for(
        self, tenant_slug: str, active_departments: tuple[ActiveDepartmentSnapshot, ...]
    ) -> DepartmentClassifier:
        try:
            layer = self._layer_cache.layer_for(tenant_slug)
            if layer is None:
                return self._classifier_without_layer
            classifier = FineTunedArabertDepartmentClassifier(layer, self._encoder_for(layer.encoder_name))
        except Exception:
            logger.exception("The classifier layer of %s cannot be used; its descriptions classify instead.", tenant_slug)
            return self._classifier_without_layer
        if not classifier.covers_any_of(active_departments):
            logger.warning(
                "The classifier layer of %s knows none of its active departments; its descriptions classify instead.",
                tenant_slug,
            )
            return self._classifier_without_layer
        return classifier
