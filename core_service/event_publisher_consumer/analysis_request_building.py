"""`ComplaintAnalysisRequestBuilder`: builds `ComplaintCreated` with the tenant policy snapshot (ADR-009).

The snapshot holds the tenant's active departments, active priority levels and
classification threshold at submission time, so the AI Microservice applies the
tenant's own configuration without reading any database, and a later change of
that configuration does not change complaints already analysed.
"""

from uuid import UUID

from message_broker import (
    ActiveDepartmentSnapshot,
    AiAnalysisSettingsSnapshot,
    ComplaintAnalysisContext,
    ComplaintCreated,
    PriorityLevelSnapshot,
)

from core_service.complaint_lifecycle.complaint_summary import NewComplaint
from core_service.repositories.tenant_setup.ai_analysis_settings_repository import AiAnalysisSettingsReader
from core_service.repositories.tenant_setup.department_repository_protocols import DepartmentReader
from core_service.repositories.tenant_setup.priority_level_repository_protocols import PriorityLevelReader
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_setup.priority_level import ranked_by_urgency


class ComplaintAnalysisRequestBuilder:
    def __init__(
        self,
        department_reader: DepartmentReader,
        priority_level_reader: PriorityLevelReader,
        ai_analysis_settings_reader: AiAnalysisSettingsReader,
    ) -> None:
        self._department_reader = department_reader
        self._priority_level_reader = priority_level_reader
        self._ai_analysis_settings_reader = ai_analysis_settings_reader

    def build_complaint_created(
        self, tenant: ResolvedTenant, complaint: NewComplaint, complaint_type_priority_level_id: UUID | None = None
    ) -> ComplaintCreated:
        """`complaint_type_priority_level_id`: the level of the type the customer chose (D17), None without one."""
        return ComplaintCreated(
            tenant_id=tenant.tenant_id,
            tenant_slug=tenant.tenant_slug,
            complaint_id=complaint.complaint_id,
            complaint_title=complaint.complaint_title,
            complaint_description=complaint.complaint_description,
            analysis_context=ComplaintAnalysisContext(
                active_departments=self._active_department_snapshots(),
                ai_analysis_settings=AiAnalysisSettingsSnapshot(
                    classification_confidence_threshold=float(
                        self._ai_analysis_settings_reader.get_ai_analysis_settings().classification_confidence_threshold
                    )
                ),
                priority_levels=self.priority_level_snapshots(),
                complaint_type_priority_level_id=complaint_type_priority_level_id,
            ),
        )

    def priority_level_snapshots(self) -> tuple[PriorityLevelSnapshot, ...]:
        """The tenant's active levels as the AI Microservice needs them, most urgent first."""
        return tuple(
            PriorityLevelSnapshot(
                priority_level_id=level.priority_level_id,
                urgency_rank=urgency_rank,
                minimum_urgency_score=float(level.minimum_urgency_score),
                trigger_keywords=level.trigger_keywords,
                is_fallback_when_assessment_fails=level.is_fallback_when_assessment_fails,
            )
            for urgency_rank, level in ranked_by_urgency(self._priority_level_reader.list_active_priority_levels())
        )

    def _active_department_snapshots(self) -> tuple[ActiveDepartmentSnapshot, ...]:
        return tuple(
            ActiveDepartmentSnapshot(
                department_id=department.department_id,
                department_name_ar=department.name_ar,
                department_name_en=department.name_en,
                department_description=department.description,
            )
            for department in self._department_reader.list_active_departments()
        )
