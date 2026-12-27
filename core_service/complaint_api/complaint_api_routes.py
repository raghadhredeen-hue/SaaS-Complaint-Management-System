"""HTTP routes of complaint intake: the complaint form (FR-09), submission (FR-10, customer only) and attachments (FR-30).
No business rules here.

Every party of a complaint uses the same attachment routes; the use case applies
the complaint's visibility and who sees which file, so the answers differ.
"""

from collections.abc import Iterator
from typing import BinaryIO
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status
from fastapi.responses import StreamingResponse

from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import (
    get_authenticated_account,
    require_complaint_visible_to_account,
    require_customer_account,
    require_permission,
)
from core_service.authentication.authentication_dependencies import get_account_display_name_reader
from core_service.authentication.permission_catalog import PermissionCode
from core_service.complaint_api.complaint_api_dependencies import (
    get_complaint_attachment_management,
    get_complaint_form_answer_reading,
    get_complaint_form_publishing,
    get_complaint_submission,
)
from core_service.complaint_api.complaint_api_schemas import (
    ComplaintAttachmentResponse,
    ComplaintAttachmentRulesResponse,
    ComplaintFormAnswerResponse,
    ComplaintFormPublicationRequest,
    ComplaintFormResponse,
    ComplaintSubmissionRequest,
    SubmittedComplaintResponse,
    complaint_form_response_for,
    form_answer_responses_for,
)
from core_service.complaint_api.complaint_attachment import ComplaintAttachment
from core_service.complaint_api.complaint_attachment_management import ComplaintAttachmentManagement
from core_service.complaint_api.complaint_submission import ComplaintSubmission
from core_service.dynamic_form_engine.complaint_form_answer_reading import ComplaintFormAnswerReading
from core_service.dynamic_form_engine.complaint_form_publishing import ComplaintFormPublishing
from core_service.repositories.authentication.user_account_repository_protocols import AccountDisplayNameReader
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant

complaint_api_router = APIRouter()

_ATTACHMENTS_TAG = "complaint-attachments"
_DOWNLOAD_CHUNK_SIZE = 64 * 1024


@complaint_api_router.post(
    "/complaints",
    operation_id="submit_complaint",
    tags=["complaints"],
    status_code=status.HTTP_201_CREATED,
    response_model=SubmittedComplaintResponse,
)
def submit_complaint(
    request: ComplaintSubmissionRequest,
    account: AuthenticatedAccount = Depends(require_customer_account),
    tenant: ResolvedTenant = Depends(resolve_request_tenant),
    complaint_submission: ComplaintSubmission = Depends(get_complaint_submission),
) -> SubmittedComplaintResponse:
    submitted = complaint_submission.submit_complaint(
        tenant, account.account_id, request.complaint_title, request.complaint_description,
        request.form_version_id, request.form_answers, complaint_type_id=request.complaint_type_id,
    )
    return SubmittedComplaintResponse(complaint_id=submitted.complaint_id, reference_number=submitted.reference_number)


_FORM_TAG = "complaint-form"


@complaint_api_router.get(
    "/complaint-form",
    operation_id="get_complaint_form",
    tags=[_FORM_TAG],
    response_model=ComplaintFormResponse,
)
def get_complaint_form(
    _account: AuthenticatedAccount = Depends(get_authenticated_account),
    publishing: ComplaintFormPublishing = Depends(get_complaint_form_publishing),
) -> ComplaintFormResponse:
    """The published form: the customer fills it, the staff and the tenant admin read it."""
    return complaint_form_response_for(publishing.published_complaint_form())


@complaint_api_router.put(
    "/complaint-form",
    operation_id="publish_complaint_form",
    tags=[_FORM_TAG],
    response_model=ComplaintFormResponse,
)
def publish_complaint_form(
    request: ComplaintFormPublicationRequest,
    account: AuthenticatedAccount = Depends(require_permission(PermissionCode.COMPLAINT_FORM_MANAGE)),
    publishing: ComplaintFormPublishing = Depends(get_complaint_form_publishing),
) -> ComplaintFormResponse:
    published = publishing.publish_complaint_form([field.changes() for field in request.fields], account.account_id)
    return complaint_form_response_for(published)


@complaint_api_router.get(
    "/complaints/{complaint_id}/form-answers",
    operation_id="list_complaint_form_answers",
    tags=[_FORM_TAG],
    response_model=list[ComplaintFormAnswerResponse],
    dependencies=[Depends(require_complaint_visible_to_account)],
)
def list_complaint_form_answers(
    complaint_id: UUID,
    reading: ComplaintFormAnswerReading = Depends(get_complaint_form_answer_reading),
) -> list[ComplaintFormAnswerResponse]:
    return form_answer_responses_for(reading.answered_fields_of(complaint_id))


@complaint_api_router.get(
    "/complaint-attachment-rules",
    operation_id="get_complaint_attachment_rules",
    tags=[_ATTACHMENTS_TAG],
    response_model=ComplaintAttachmentRulesResponse,
)
def get_complaint_attachment_rules(
    _account: AuthenticatedAccount = Depends(get_authenticated_account),
) -> ComplaintAttachmentRulesResponse:
    return ComplaintAttachmentRulesResponse.current()


@complaint_api_router.post(
    "/complaints/{complaint_id}/attachments",
    operation_id="add_complaint_attachment",
    tags=[_ATTACHMENTS_TAG],
    status_code=status.HTTP_201_CREATED,
    response_model=ComplaintAttachmentResponse,
)
def add_complaint_attachment(
    complaint_id: UUID,
    file: UploadFile = File(...),
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    management: ComplaintAttachmentManagement = Depends(get_complaint_attachment_management),
    display_names: AccountDisplayNameReader = Depends(get_account_display_name_reader),
) -> ComplaintAttachmentResponse:
    attachment = management.add_attachment(account, complaint_id, file.filename or "", file.file)
    return _responses_for(account, [attachment], display_names)[0]


@complaint_api_router.get(
    "/complaints/{complaint_id}/attachments",
    operation_id="list_complaint_attachments",
    tags=[_ATTACHMENTS_TAG],
    response_model=list[ComplaintAttachmentResponse],
)
def list_complaint_attachments(
    complaint_id: UUID,
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    management: ComplaintAttachmentManagement = Depends(get_complaint_attachment_management),
    display_names: AccountDisplayNameReader = Depends(get_account_display_name_reader),
) -> list[ComplaintAttachmentResponse]:
    return _responses_for(account, management.list_attachments(account, complaint_id), display_names)


@complaint_api_router.get(
    "/complaints/{complaint_id}/attachments/{complaint_attachment_id}",
    operation_id="download_complaint_attachment",
    tags=[_ATTACHMENTS_TAG],
    response_class=StreamingResponse,
    responses={200: {"content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}}}},
)
def download_complaint_attachment(
    complaint_id: UUID,
    complaint_attachment_id: UUID,
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    management: ComplaintAttachmentManagement = Depends(get_complaint_attachment_management),
) -> StreamingResponse:
    attachment, content = management.open_attachment(account, complaint_id, complaint_attachment_id)
    return StreamingResponse(
        _chunks_of(content),
        media_type=attachment.file_type.content_type,
        headers={
            # Always a download, never shown in the page: a file cannot run in the platform's address.
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(attachment.file_name, safe='')}",
            "Content-Length": str(attachment.size_in_bytes),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


@complaint_api_router.delete(
    "/complaints/{complaint_id}/attachments/{complaint_attachment_id}",
    operation_id="remove_complaint_attachment",
    tags=[_ATTACHMENTS_TAG],
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_complaint_attachment(
    complaint_id: UUID,
    complaint_attachment_id: UUID,
    account: AuthenticatedAccount = Depends(get_authenticated_account),
    management: ComplaintAttachmentManagement = Depends(get_complaint_attachment_management),
) -> None:
    management.remove_attachment(account, complaint_id, complaint_attachment_id)


def _responses_for(
    account: AuthenticatedAccount, attachments: list[ComplaintAttachment], display_names: AccountDisplayNameReader
) -> list[ComplaintAttachmentResponse]:
    """The staff see who attached each file; the customer sees only their own files, so no name is sent."""
    names = {} if account.is_customer else display_names.display_names_of(
        {attachment.uploaded_by_account_id for attachment in attachments}
    )
    return [
        ComplaintAttachmentResponse.from_attachment(
            attachment, account.account_id, names.get(attachment.uploaded_by_account_id)
        )
        for attachment in attachments
    ]


def _chunks_of(content: BinaryIO) -> Iterator[bytes]:
    with content:
        while chunk := content.read(_DOWNLOAD_CHUNK_SIZE):
            yield chunk
