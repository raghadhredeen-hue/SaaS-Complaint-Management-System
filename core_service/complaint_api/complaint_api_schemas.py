"""Request and response shapes (DTOs) of complaint intake: the complaint form (FR-09), submission (FR-10) and attachments (FR-30)."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictFloat, StrictInt, StrictStr, StringConstraints

from core_service.complaint_api.complaint_attachment import (
    MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES,
    MAXIMUM_COMPLAINT_ATTACHMENTS,
    ComplaintAttachment,
)
from core_service.complaint_api.complaint_attachment_file_types import (
    ALLOWED_COMPLAINT_ATTACHMENT_EXTENSIONS,
    ComplaintAttachmentFileType,
)
from core_service.complaint_lifecycle.complaint_field_limits import (
    MAXIMUM_COMPLAINT_DESCRIPTION_LENGTH,
    MAXIMUM_COMPLAINT_TITLE_LENGTH,
)
from core_service.dynamic_form_engine.complaint_form_answer_reading import AnsweredFormField
from core_service.dynamic_form_engine.complaint_form_publishing import ComplaintFormFieldChanges
from core_service.dynamic_form_engine.complaint_form_version import (
    MAXIMUM_COMPLAINT_FORM_FIELDS,
    MAXIMUM_FORM_FIELD_LABEL_LENGTH,
    ComplaintFormField,
    ComplaintFormFieldType,
    ComplaintFormVersion,
)


class ComplaintSubmissionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    complaint_title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_COMPLAINT_TITLE_LENGTH)
    ]
    complaint_description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_COMPLAINT_DESCRIPTION_LENGTH)
    ]
    # FR-09: the published form the customer filled, and the answers by field key (the server checks both).
    form_version_id: UUID | None = None
    complaint_type_id: UUID | None = None  # D17: optional, one of the types `GET /complaint-types` lists
    form_answers: dict[str, StrictStr | StrictInt | StrictFloat | None] = Field(
        default_factory=dict, max_length=MAXIMUM_COMPLAINT_FORM_FIELDS
    )


class SubmittedComplaintResponse(BaseModel):
    complaint_id: UUID
    reference_number: str


class ComplaintAttachmentRulesResponse(BaseModel):
    """What the file picker accepts, from the same constants the server enforces (FR-30)."""

    maximum_attachments: int
    maximum_size_in_bytes: int
    allowed_extensions: list[str]

    @classmethod
    def current(cls) -> "ComplaintAttachmentRulesResponse":
        return cls(
            maximum_attachments=MAXIMUM_COMPLAINT_ATTACHMENTS,
            maximum_size_in_bytes=MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES,
            allowed_extensions=list(ALLOWED_COMPLAINT_ATTACHMENT_EXTENSIONS),
        )


class ComplaintAttachmentResponse(BaseModel):
    complaint_attachment_id: UUID
    file_name: str
    file_type: ComplaintAttachmentFileType
    size_in_bytes: int
    uploaded_at: datetime
    uploaded_by_customer: bool
    uploaded_by_this_account: bool
    uploaded_by_display_name: str | None  # staff only; the customer sees only their own files

    @classmethod
    def from_attachment(
        cls, attachment: ComplaintAttachment, requesting_account_id: UUID, uploader_display_name: str | None
    ) -> "ComplaintAttachmentResponse":
        return cls(
            complaint_attachment_id=attachment.complaint_attachment_id,
            file_name=attachment.file_name,
            file_type=attachment.file_type,
            size_in_bytes=attachment.size_in_bytes,
            uploaded_at=attachment.uploaded_at,
            uploaded_by_customer=attachment.uploaded_by_customer,
            uploaded_by_this_account=attachment.uploaded_by_account_id == requesting_account_id,
            uploaded_by_display_name=uploader_display_name,
        )


# ---- FR-09: the complaint form -----------------------------------------------------------------------------

FormFieldLabel = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMUM_FORM_FIELD_LABEL_LENGTH)]


class ComplaintFormFieldInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str | None = None  # None: a new field, which gets its key from the server
    field_type: ComplaintFormFieldType
    label_ar: FormFieldLabel
    label_en: FormFieldLabel
    is_required: bool = False

    def changes(self) -> ComplaintFormFieldChanges:
        return ComplaintFormFieldChanges(self.key, self.field_type, self.label_ar, self.label_en, self.is_required)


class ComplaintFormPublicationRequest(BaseModel):
    """The whole form, in order: saving it publishes it as a new version."""

    model_config = ConfigDict(extra="forbid")

    fields: list[ComplaintFormFieldInput] = Field(max_length=MAXIMUM_COMPLAINT_FORM_FIELDS)


class ComplaintFormFieldResponse(BaseModel):
    key: str
    field_type: ComplaintFormFieldType
    label_ar: str
    label_en: str
    is_required: bool


class ComplaintFormResponse(BaseModel):
    """The published form; without one, no version and no fields (a complaint is its title and description)."""

    complaint_form_version_id: UUID | None
    version_number: int | None
    published_at: datetime | None
    fields: list[ComplaintFormFieldResponse]
    maximum_fields: int


class ComplaintFormAnswerResponse(BaseModel):
    key: str
    field_type: ComplaintFormFieldType
    label_ar: str
    label_en: str
    answer: str | int | float  # a date is "YYYY-MM-DD"


def _field_response(field: ComplaintFormField) -> ComplaintFormFieldResponse:
    return ComplaintFormFieldResponse(
        key=field.key, field_type=field.field_type, label_ar=field.label_ar, label_en=field.label_en,
        is_required=field.is_required,
    )


def complaint_form_response_for(version: ComplaintFormVersion | None) -> ComplaintFormResponse:
    return ComplaintFormResponse(
        complaint_form_version_id=version.complaint_form_version_id if version else None,
        version_number=version.version_number if version else None,
        published_at=version.published_at if version else None,
        fields=[_field_response(field) for field in version.fields] if version else [],
        maximum_fields=MAXIMUM_COMPLAINT_FORM_FIELDS,
    )


def form_answer_responses_for(answered: list[AnsweredFormField]) -> list[ComplaintFormAnswerResponse]:
    return [
        ComplaintFormAnswerResponse(
            key=item.field.key, field_type=item.field.field_type, label_ar=item.field.label_ar,
            label_en=item.field.label_en, answer=item.answer,
        )
        for item in answered
    ]
