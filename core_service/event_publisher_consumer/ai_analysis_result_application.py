"""`AiAnalysisResultApplication`: applies one `AIAnalysisCompleted` to its complaint (FR-12, FR-13).

The result arrives asynchronously, maybe after a person already corrected the
complaint, and maybe twice. Both writers ignore the result when a person chose
first, and applying the same result again gives the same complaint, so the
consumer can safely re-deliver a message. The text embedding the result carries (FR-35)
is stored too, in the same transaction; a result without one stores nothing. So are the
extracted details (FR-40), whoever chose the department and the priority: they describe the
text, not a decision. A result without the step (`None`) leaves them as they were.
"""

from message_broker import AIAnalysisCompleted

from core_service.complaint_lifecycle.complaint_department_routing import ComplaintDepartmentRouting
from core_service.complaint_lifecycle.complaint_priority_assignment import ComplaintPriorityAssignment
from core_service.complaint_lifecycle.complaint_summary import ComplaintExtractedDetail
from core_service.event_publisher_consumer.complaint_text_embedding_storage import ComplaintTextEmbeddingStorage
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintExtractedDetailsWriter,
)


class AiAnalysisResultApplication:
    def __init__(
        self,
        complaint_department_routing: ComplaintDepartmentRouting,
        complaint_priority_assignment: ComplaintPriorityAssignment,
        complaint_text_embedding_storage: ComplaintTextEmbeddingStorage | None = None,
        complaint_extracted_details_writer: ComplaintExtractedDetailsWriter | None = None,
    ) -> None:
        self._complaint_department_routing = complaint_department_routing
        self._complaint_priority_assignment = complaint_priority_assignment
        self._complaint_text_embedding_storage = complaint_text_embedding_storage
        self._complaint_extracted_details_writer = complaint_extracted_details_writer

    def apply_ai_analysis_result(self, result: AIAnalysisCompleted) -> None:
        self._complaint_department_routing.route_from_ai_analysis(
            result.complaint_id, result.suggested_department_id, result.is_unclassified
        )
        self._complaint_priority_assignment.assign_from_ai_analysis(
            result.complaint_id, result.priority_level_id, result.priority_assessment_failed
        )
        if self._complaint_extracted_details_writer is not None and result.extracted_complaint_details is not None:
            self._complaint_extracted_details_writer.record_extracted_complaint_details(result.complaint_id, tuple(
                ComplaintExtractedDetail(detail.detail_kind, detail.detail_text) for detail in result.extracted_complaint_details
            ))
        if self._complaint_text_embedding_storage is not None:
            self._complaint_text_embedding_storage.store_complaint_text_embedding(
                result.complaint_id, result.complaint_text_embedding_encoder, result.complaint_text_embedding
            )
