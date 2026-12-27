"""In-memory implementation of the complaint form answers reader and writer (FR-09): one entry per complaint."""

from collections.abc import Iterable
from uuid import UUID

from core_service.complaint_lifecycle.complaint_summary import ComplaintFormAnswers


class InMemoryComplaintFormAnswersRepository:
    def __init__(self) -> None:
        self.answers: dict[UUID, ComplaintFormAnswers] = {}

    def find_complaint_form_answers(self, complaint_id: UUID) -> ComplaintFormAnswers | None:
        return self.answers.get(complaint_id)

    def find_complaint_form_answers_of(self, complaint_ids: Iterable[UUID]) -> dict[UUID, ComplaintFormAnswers]:
        return {complaint_id: self.answers[complaint_id] for complaint_id in complaint_ids if complaint_id in self.answers}

    def add_complaint_form_answers(self, complaint_id: UUID, answers: ComplaintFormAnswers) -> None:
        assert complaint_id not in self.answers, "the collection keeps one answers document per complaint"
        self.answers[complaint_id] = answers
