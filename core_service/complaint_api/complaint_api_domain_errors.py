"""The rules of complaint intake that a request can break: the complaint form (FR-09) and the attachments (FR-30)."""

from uuid import UUID

from core_service.complaint_api.complaint_attachment import (
    MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES,
    MAXIMUM_COMPLAINT_ATTACHMENTS,
)
from core_service.complaint_api.complaint_attachment_file_types import ALLOWED_COMPLAINT_ATTACHMENT_EXTENSIONS
from core_service.domain_rule_violation import DomainRuleViolation


class ComplaintAttachmentNotFound(DomainRuleViolation):
    """No such file on this complaint, or one this account does not see (a staff file, for the customer)."""

    def __init__(self, complaint_attachment_id: UUID) -> None:
        super().__init__("No attachment with this id.", {"complaint_attachment_id": str(complaint_attachment_id)})


class ComplaintAttachmentTypeNotAllowed(DomainRuleViolation):
    def __init__(self) -> None:
        super().__init__(
            "Only JPEG, PNG, PDF, DOCX and XLSX files can be attached, with the extension of their type.",
            {"allowed_extensions": ", ".join(ALLOWED_COMPLAINT_ATTACHMENT_EXTENSIONS)},
        )


class ComplaintAttachmentTooLarge(DomainRuleViolation):
    def __init__(self) -> None:
        super().__init__(
            "The file is larger than an attachment can be.",
            {"maximum_size_in_bytes": str(MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES)},
        )


class ComplaintAttachmentLimitReached(DomainRuleViolation):
    def __init__(self) -> None:
        super().__init__(
            "The complaint already has as many attachments as it can.",
            {"maximum_attachments": str(MAXIMUM_COMPLAINT_ATTACHMENTS)},
        )


class ComplaintClosedForAttachments(DomainRuleViolation):
    """A closed complaint keeps its files as they are: none added, none removed."""

    def __init__(self, complaint_id: UUID) -> None:
        super().__init__("The complaint is closed: its attachments cannot change.", {"complaint_id": str(complaint_id)})


class ComplaintAttachmentRemovalNotAllowed(DomainRuleViolation):
    """Only who attached a file can remove it."""

    def __init__(self, complaint_attachment_id: UUID) -> None:
        super().__init__(
            "Only who attached this file can remove it.", {"complaint_attachment_id": str(complaint_attachment_id)}
        )


class ComplaintFormDefinitionInvalid(DomainRuleViolation):
    """The fields sent for a new form version break a rule: too many, a key that is not the form's, a key sent twice,
    or a field whose type was changed (a field keeps its type; a new field gets a new key)."""

    def __init__(self, reason: str, field_key: str | None = None) -> None:
        super().__init__("The complaint form cannot be saved.", {"reason": reason, "field_key": field_key})


class ComplaintFormVersionOutdated(DomainRuleViolation):
    """The customer filled another version of the form than the published one: the form changed meanwhile."""

    def __init__(self, published_version_id: UUID | None) -> None:
        super().__init__(
            "The complaint form changed; load it again.",
            {"complaint_form_version_id": str(published_version_id) if published_version_id else None},
        )


class ComplaintFormAnswersInvalid(DomainRuleViolation):
    """Answers that do not fit their fields; `problems` gives a reason for each field key."""

    def __init__(self, problems: dict[str, str]) -> None:
        super().__init__("Some answers of the complaint form are not valid.", {"problems": problems})
        self.problems = problems
