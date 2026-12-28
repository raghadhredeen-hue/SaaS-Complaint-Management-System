"""`ComplaintCreated` carries the tenant's own configuration, read from its database (ADR-009, FR-12, FR-13).

The AI Microservice classifies with exactly these departments, this threshold
and these priority levels; nothing in the analysis is a fixed value.
"""

from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

from core_service.complaint_lifecycle.complaint_summary import NewComplaint
from core_service.event_publisher_consumer.analysis_request_building import ComplaintAnalysisRequestBuilder
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_setup.department import Department
from core_service.tests.in_memory_repositories.in_memory_account_and_settings_readers import InMemoryAiAnalysisSettingsRepository
from core_service.tests.in_memory_repositories.in_memory_department_repository import InMemoryDepartmentRepository
from core_service.tests.in_memory_repositories.in_memory_priority_level_repository import InMemoryPriorityLevelRepository

TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")
BILLING = Department(uuid4(), "الفوترة", "Billing", "فاتورة مبلغ دفع", True)
CLOSED_BRANCH = Department(uuid4(), "فرع مغلق", "Closed branch", "", False)


def _complaint_created(priority_levels, threshold=Decimal("0.75")):
    builder = ComplaintAnalysisRequestBuilder(
        InMemoryDepartmentRepository([BILLING, CLOSED_BRANCH]),
        InMemoryPriorityLevelRepository(priority_levels),
        InMemoryAiAnalysisSettingsRepository(threshold),
    )
    complaint = NewComplaint(uuid4(), "C-000001", uuid4(), "فاتورة مضاعفة", "خُصم المبلغ مرتين")
    return builder.build_complaint_created(TENANT, complaint)


def test_the_event_carries_the_tenant_departments_threshold_and_complaint_text(seeded_priority_levels) -> None:
    event = _complaint_created(seeded_priority_levels)

    assert (event.tenant_id, event.tenant_slug) == (TENANT.tenant_id, "north-telecom")
    assert (event.complaint_title, event.complaint_description) == ("فاتورة مضاعفة", "خُصم المبلغ مرتين")
    assert [department.department_id for department in event.analysis_context.active_departments] == [BILLING.department_id]
    assert event.analysis_context.active_departments[0].department_description == "فاتورة مبلغ دفع"
    assert event.analysis_context.ai_analysis_settings.classification_confidence_threshold == 0.75


def test_snapshots_carry_active_levels_ranked_by_urgency(seeded_priority_levels) -> None:
    high, medium, low = seeded_priority_levels

    snapshots = _complaint_created([low, replace(high, trigger_keywords=("حريق",)), medium]).analysis_context.priority_levels

    assert [(snapshot.urgency_rank, snapshot.minimum_urgency_score) for snapshot in snapshots] == [
        (1, 0.7), (2, 0.4), (3, 0.0),
    ]
    assert snapshots[0].trigger_keywords == ("حريق",)
    assert [snapshot.is_fallback_when_assessment_fails for snapshot in snapshots] == [False, True, False]


def test_inactive_levels_never_reach_the_ai_microservice(seeded_priority_levels) -> None:
    high, medium, low = seeded_priority_levels

    snapshots = _complaint_created([replace(high, is_active=False), medium, low]).analysis_context.priority_levels

    assert high.priority_level_id not in {snapshot.priority_level_id for snapshot in snapshots}
