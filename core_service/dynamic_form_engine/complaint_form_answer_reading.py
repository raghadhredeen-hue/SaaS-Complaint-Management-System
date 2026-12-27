"""`ComplaintFormAnswerReading`: the answers of a complaint's form with the fields they answer (FR-09).

The fields come from the version the complaint was submitted with, not from the published
one, so a later change of the form never changes what an old complaint says. The route has
already checked that the account sees the complaint; its parties all see the answers.
"""

from dataclasses import dataclass
from uuid import UUID

from core_service.dynamic_form_engine.complaint_form_version import ComplaintFormField
from core_service.dynamic_form_engine.form_answer_validation import FormAnswer
from core_service.repositories.complaint_lifecycle.complaint_record_repository_protocols import (
    ComplaintFormAnswersReader,
)
from core_service.repositories.dynamic_form_engine.complaint_form_version_repository_protocols import (
    ComplaintFormVersionReader,
)


@dataclass(frozen=True, slots=True)
class AnsweredFormField:
    field: ComplaintFormField
    answer: FormAnswer


class ComplaintFormAnswerReading:
    def __init__(
        self,
        complaint_form_answers_reader: ComplaintFormAnswersReader,
        complaint_form_version_reader: ComplaintFormVersionReader,
    ) -> None:
        self._answers = complaint_form_answers_reader
        self._versions = complaint_form_version_reader

    def answered_fields_of(self, complaint_id: UUID) -> list[AnsweredFormField]:
        """In the order of the form; fields left empty are not listed."""
        found = self._answers.find_complaint_form_answers(complaint_id)
        if found is None or found.form_version_id is None:
            return []
        version = self._versions.find_complaint_form_version(found.form_version_id)
        if version is None:
            return []
        return [
            AnsweredFormField(field, found.form_answers[field.key])
            for field in version.fields
            if field.key in found.form_answers
        ]
