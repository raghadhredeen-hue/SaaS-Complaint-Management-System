"""`FineTunedArabertDepartmentClassifier`: a tenant's own layer scores the departments (FR-12, D9).

The shared encoder turns the complaint into a vector, and the tenant's layer gives one
probability per department it was trained on. Only the tenant's active departments are
scored (the event says which): a trained department that is now inactive is left out and
the others are scaled to sum to 1; an active department the layer never saw scores 0.
"""

from message_broker import ActiveDepartmentSnapshot

from ai_microservice.classification.arabert_encoder_loading import TextEncoder
from ai_microservice.classification.department_classifier_protocol import DepartmentCandidateScores
from ai_microservice.classification.tenant_classifier_layer import TenantClassifierLayer


class FineTunedArabertDepartmentClassifier:
    def __init__(self, layer: TenantClassifierLayer, encoder: TextEncoder) -> None:
        if encoder.encoder_name != layer.encoder_name:
            raise ValueError(f"The layer needs the encoder {layer.encoder_name!r}, not {encoder.encoder_name!r}.")
        self._layer = layer
        self._encoder = encoder

    def covers_any_of(self, active_departments: tuple[ActiveDepartmentSnapshot, ...]) -> bool:
        return bool({department.department_id for department in active_departments} & set(self._layer.department_ids))

    def score_departments(
        self, normalized_complaint_text: str, active_departments: tuple[ActiveDepartmentSnapshot, ...]
    ) -> DepartmentCandidateScores:
        probabilities = self._layer.department_probabilities(self._encoder.encode([normalized_complaint_text]))[0]
        probability_by_department_id = dict(zip(self._layer.department_ids, probabilities.tolist()))
        active_ids = [department.department_id for department in active_departments]
        active_total = sum(probability_by_department_id.get(department_id, 0.0) for department_id in active_ids)
        return DepartmentCandidateScores(
            confidence_by_department_id={
                department_id: (probability_by_department_id.get(department_id, 0.0) / active_total) if active_total else 0.0
                for department_id in active_ids
            },
            classifier_model_version=self._layer.model_version,
        )
