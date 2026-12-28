"""`ComplaintCreated`: published by Core Service after a complaint is saved (ADR-004, ADR-009).

It carries the complaint text and a snapshot of the tenant policy, so the AI
Microservice applies the policy without reading any database. Changing the
policy later does not affect complaints already analysed.
"""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from message_broker.ai_analysis_settings_snapshot import AiAnalysisSettingsSnapshot
from message_broker.priority_level_snapshot import PriorityLevelSnapshot

COMPLAINT_CREATED_SCHEMA_VERSION = 1


class ActiveDepartmentSnapshot(BaseModel):
    """One active department of the tenant: the only departments the classifier may suggest."""

    model_config = ConfigDict(frozen=True)

    department_id: UUID
    department_name_ar: str
    department_name_en: str
    department_description: str = ""


class CatalogItemSnapshot(BaseModel):
    model_config = ConfigDict(frozen=True)

    catalog_item_id: UUID
    catalog_item_name: str


class ComplaintAnalysisContext(BaseModel):
    model_config = ConfigDict(frozen=True)

    active_departments: tuple[ActiveDepartmentSnapshot, ...]
    product_and_service_catalog: tuple[CatalogItemSnapshot, ...] = ()
    ai_analysis_settings: AiAnalysisSettingsSnapshot
    priority_levels: tuple[PriorityLevelSnapshot, ...] = Field(
        min_length=1,
        description="The tenant's active priority levels. Exactly one is the fallback (ADR-016).",
    )
    complaint_type_priority_level_id: UUID | None = Field(
        default=None,
        description="D17: the priority level of the complaint type the customer chose, None without a type.",
    )


class ComplaintCreated(BaseModel):
    model_config = ConfigDict(frozen=True)

    schema_version: int = COMPLAINT_CREATED_SCHEMA_VERSION
    tenant_id: UUID
    tenant_slug: str
    complaint_id: UUID
    complaint_title: str
    complaint_description: str
    analysis_context: ComplaintAnalysisContext
