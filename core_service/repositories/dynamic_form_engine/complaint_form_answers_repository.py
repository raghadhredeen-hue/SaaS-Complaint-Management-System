"""Document Database implementation of the complaint form answers reader and writer (FR-09).

One document per complaint in the tenant's `complaint_form_answers_<slug>` collection:
the complaint, the form version it was submitted with, and the answers by field key.
The complaint itself is in the tenant's PostgreSQL database: `complaint_id` and
`form_version_id` are references the application keeps, with no foreign key across the
two stores. A complaint without a form has no document.
"""

from collections.abc import Iterable
from uuid import UUID

from core_service.complaint_lifecycle.complaint_summary import ComplaintFormAnswers
from core_service.repositories.dynamic_form_engine.tenant_document_collections import (
    TenantDocumentCollections,
    uuid_of,
    uuid_value,
)


class DocumentComplaintFormAnswersRepository:
    def __init__(self, collections: TenantDocumentCollections) -> None:
        self._answers = collections.complaint_form_answers

    def find_complaint_form_answers(self, complaint_id: UUID) -> ComplaintFormAnswers | None:
        document = self._answers.find_one({"complaint_id": uuid_value(complaint_id)})
        return _answers_of(document) if document else None

    def find_complaint_form_answers_of(self, complaint_ids: Iterable[UUID]) -> dict[UUID, ComplaintFormAnswers]:
        wanted = [uuid_value(complaint_id) for complaint_id in complaint_ids]
        if not wanted:
            return {}
        return {
            uuid_of(document["complaint_id"]): _answers_of(document)
            for document in self._answers.find({"complaint_id": {"$in": wanted}})
        }

    def add_complaint_form_answers(self, complaint_id: UUID, answers: ComplaintFormAnswers) -> None:
        self._answers.insert_one({
            "complaint_id": uuid_value(complaint_id),
            "form_version_id": uuid_value(answers.form_version_id),
            "answers": dict(answers.form_answers),
        })


def _answers_of(document: dict) -> ComplaintFormAnswers:
    return ComplaintFormAnswers(uuid_of(document["form_version_id"]), dict(document["answers"]))
