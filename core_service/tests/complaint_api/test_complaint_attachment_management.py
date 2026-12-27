"""FR-30: the parties of a complaint attach files while it is not closed; the customer sees only their own files."""

import io
from uuid import uuid4

import pytest

from core_service.authentication.account_type import AccountType
from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck
from core_service.complaint_api.complaint_api_domain_errors import (
    ComplaintAttachmentLimitReached,
    ComplaintAttachmentNotFound,
    ComplaintAttachmentRemovalNotAllowed,
    ComplaintAttachmentTooLarge,
    ComplaintAttachmentTypeNotAllowed,
    ComplaintClosedForAttachments,
)
from core_service.complaint_api.complaint_attachment import (
    MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES,
    MAXIMUM_COMPLAINT_ATTACHMENTS,
    complaint_attachment_file_key,
)
from core_service.complaint_api.complaint_attachment_file_types import ComplaintAttachmentFileType
from core_service.complaint_api.complaint_attachment_management import (
    ComplaintAttachmentManagement,
    subscribe_removed_attachment_files_deletion,
)
from core_service.complaint_lifecycle.complaint_domain_errors import ComplaintNotFound
from core_service.complaint_lifecycle.complaint_domain_events import (
    ComplaintAttachmentAdded,
    ComplaintAttachmentRemoved,
)
from core_service.complaint_lifecycle.complaint_enums import ComplaintStatus
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tests.complaint_api.attachment_file_samples import DOCX_CONTENT, EXECUTABLE_CONTENT, JPEG_CONTENT, PDF_CONTENT
from core_service.tests.http_test_application import account_with
from core_service.tests.in_memory_repositories.in_memory_complaint_attachment_repository import (
    InMemoryComplaintAttachmentRepository,
    InMemoryTenantFileStorage,
)
from core_service.tests.in_memory_repositories.in_memory_complaint_record_repository import InMemoryComplaintRecordRepository

CUSTOMER = account_with(AccountType.CUSTOMER)
EMPLOYEE = account_with(AccountType.TENANT_EMPLOYEE)
TENANT_ADMIN = account_with(AccountType.TENANT_ADMIN)


class Setting:
    def __init__(self) -> None:
        self.complaints = InMemoryComplaintRecordRepository()
        self.attachments = InMemoryComplaintAttachmentRepository(self.complaints)
        self.storage = InMemoryTenantFileStorage()
        self.events: list[object] = []
        subscriptions = DomainEventSubscriptions()
        for event_type in (ComplaintAttachmentAdded, ComplaintAttachmentRemoved):
            subscriptions.subscribe_in_transaction(event_type, self.events.append)
        subscribe_removed_attachment_files_deletion(subscriptions, self.storage)
        self.dispatcher = DomainEventDispatcher(subscriptions)
        self.management = ComplaintAttachmentManagement(
            ComplaintVisibilityCheck(self.complaints), self.attachments, self.attachments, self.storage, self.dispatcher
        )
        self.complaint = self.complaints.add_complaint(
            customer_account_id=CUSTOMER.account_id, assigned_employee_account_id=EMPLOYEE.account_id
        )

    def attach(self, account, file_name="إيصال.pdf", content=PDF_CONTENT, complaint=None):
        complaint_id = (complaint or self.complaint).complaint_id
        return self.management.add_attachment(account, complaint_id, file_name, io.BytesIO(content))


@pytest.fixture
def setting() -> Setting:
    return Setting()


@pytest.mark.parametrize("account", [CUSTOMER, EMPLOYEE, TENANT_ADMIN], ids=["customer", "employee", "tenant admin"])
def test_every_party_of_the_complaint_can_attach_a_file(setting, account) -> None:
    attachment = setting.attach(account)

    assert attachment.file_type is ComplaintAttachmentFileType.PDF
    assert attachment.uploaded_by_account_id == account.account_id
    assert attachment.uploaded_by_customer is account.is_customer
    assert attachment.size_in_bytes == len(PDF_CONTENT)
    assert setting.storage.files[attachment.file_key] == PDF_CONTENT
    assert setting.events == [ComplaintAttachmentAdded(
        setting.complaint.complaint_id, attachment.complaint_attachment_id, "إيصال.pdf", len(PDF_CONTENT),
        account.account_id,
    )]


@pytest.mark.parametrize("outsider", [
    account_with(AccountType.CUSTOMER), account_with(AccountType.TENANT_EMPLOYEE),
], ids=["another customer", "an employee it is not assigned to"])
def test_who_does_not_see_the_complaint_cannot_attach_to_it(setting, outsider) -> None:
    with pytest.raises(ComplaintNotFound):
        setting.attach(outsider)
    assert setting.storage.files == {}


def test_a_closed_complaint_takes_no_file_but_a_resolved_one_does(setting) -> None:
    setting.complaint.status = ComplaintStatus.RESOLVED
    setting.attach(CUSTOMER)

    setting.complaint.status = ComplaintStatus.CLOSED
    with pytest.raises(ComplaintClosedForAttachments):
        setting.attach(CUSTOMER)
    assert len(setting.storage.files) == 1


def test_the_limit_counts_the_files_of_every_party_and_locks_the_complaint(setting) -> None:
    for index in range(MAXIMUM_COMPLAINT_ATTACHMENTS):
        setting.attach(CUSTOMER if index % 2 else EMPLOYEE, file_name=f"{index}.pdf")

    with pytest.raises(ComplaintAttachmentLimitReached):
        setting.attach(TENANT_ADMIN)
    assert len(setting.storage.files) == MAXIMUM_COMPLAINT_ATTACHMENTS
    assert setting.attachments.complaint_lock_count == MAXIMUM_COMPLAINT_ATTACHMENTS + 1


def test_a_file_of_the_maximum_size_is_taken_and_one_byte_more_is_refused(setting) -> None:
    padding = MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES - len(PDF_CONTENT)
    largest = setting.attach(CUSTOMER, content=PDF_CONTENT + b"\n" * padding)
    assert largest.size_in_bytes == MAXIMUM_COMPLAINT_ATTACHMENT_SIZE_IN_BYTES

    with pytest.raises(ComplaintAttachmentTooLarge):
        setting.attach(CUSTOMER, content=PDF_CONTENT + b"\n" * (padding + 1))
    assert len(setting.storage.files) == 1


def test_a_file_of_another_type_is_refused_before_anything_is_stored(setting) -> None:
    with pytest.raises(ComplaintAttachmentTypeNotAllowed):
        setting.attach(CUSTOMER, file_name="invoice.pdf", content=EXECUTABLE_CONTENT)
    assert setting.storage.files == {}
    assert setting.events == []


@pytest.mark.parametrize(("sent_name", "kept_name"), [
    ("C:\\fakepath\\فاتورة.pdf", "فاتورة.pdf"),
    ("../../etc/receipt.pdf", "receipt.pdf"),
    ("bill\x00\nof march.pdf", "bill of march.pdf"),
    ("   .pdf", "attachment.pdf"),
    ("ا" * 300 + ".pdf", "ا" * 251 + ".pdf"),
])
def test_the_file_name_is_kept_without_folders_or_control_characters(setting, sent_name, kept_name) -> None:
    assert setting.attach(CUSTOMER, file_name=sent_name).file_name == kept_name


def test_the_customer_sees_only_their_own_files_and_the_staff_see_every_file(setting) -> None:
    customer_file = setting.attach(CUSTOMER, file_name="customer.pdf")
    staff_file = setting.attach(EMPLOYEE, file_name="refund.docx", content=DOCX_CONTENT)
    complaint_id = setting.complaint.complaint_id

    assert setting.management.list_attachments(CUSTOMER, complaint_id) == [customer_file]
    assert setting.management.list_attachments(TENANT_ADMIN, complaint_id) == [customer_file, staff_file]
    with pytest.raises(ComplaintAttachmentNotFound):
        setting.management.open_attachment(CUSTOMER, complaint_id, staff_file.complaint_attachment_id)

    attachment, content = setting.management.open_attachment(EMPLOYEE, complaint_id, customer_file.complaint_attachment_id)
    assert attachment == customer_file
    assert content.read() == PDF_CONTENT


def test_listing_and_opening_follow_the_visibility_of_the_complaint(setting) -> None:
    attachment = setting.attach(CUSTOMER)
    outsider = account_with(AccountType.TENANT_EMPLOYEE)
    with pytest.raises(ComplaintNotFound):
        setting.management.list_attachments(outsider, setting.complaint.complaint_id)
    with pytest.raises(ComplaintNotFound):
        setting.management.open_attachment(outsider, setting.complaint.complaint_id, attachment.complaint_attachment_id)


def test_who_attached_a_file_removes_it_and_the_file_goes_after_the_commit(setting) -> None:
    attachment = setting.attach(EMPLOYEE, file_name="photo.jpg", content=JPEG_CONTENT)
    setting.events.clear()

    setting.management.remove_attachment(EMPLOYEE, setting.complaint.complaint_id, attachment.complaint_attachment_id)

    assert setting.attachments.attachments == {}
    assert setting.events == [ComplaintAttachmentRemoved(
        setting.complaint.complaint_id, attachment.complaint_attachment_id, "photo.jpg", EMPLOYEE.account_id
    )]
    assert attachment.file_key in setting.storage.files  # still there: the change may yet be rolled back
    setting.dispatcher.run_after_commit_subscribers()
    assert setting.storage.files == {}


def test_nobody_else_removes_a_file_and_nothing_is_removed_once_closed(setting) -> None:
    customer_file = setting.attach(CUSTOMER)
    staff_file = setting.attach(TENANT_ADMIN, file_name="note.pdf")
    complaint_id = setting.complaint.complaint_id

    with pytest.raises(ComplaintAttachmentRemovalNotAllowed):
        setting.management.remove_attachment(TENANT_ADMIN, complaint_id, customer_file.complaint_attachment_id)
    with pytest.raises(ComplaintAttachmentNotFound):  # the customer does not see a staff file at all
        setting.management.remove_attachment(CUSTOMER, complaint_id, staff_file.complaint_attachment_id)
    with pytest.raises(ComplaintAttachmentNotFound):
        setting.management.remove_attachment(CUSTOMER, complaint_id, uuid4())

    setting.complaint.status = ComplaintStatus.CLOSED
    with pytest.raises(ComplaintClosedForAttachments):
        setting.management.remove_attachment(CUSTOMER, complaint_id, customer_file.complaint_attachment_id)
    assert len(setting.attachments.attachments) == 2


def test_an_attachment_of_another_complaint_is_not_found_through_this_one(setting) -> None:
    other = setting.complaints.add_complaint(customer_account_id=CUSTOMER.account_id)
    attachment = setting.attach(CUSTOMER, complaint=other)
    with pytest.raises(ComplaintAttachmentNotFound):
        setting.management.open_attachment(CUSTOMER, setting.complaint.complaint_id, attachment.complaint_attachment_id)
    assert attachment.file_key == complaint_attachment_file_key(other.complaint_id, attachment.complaint_attachment_id)


def test_a_row_whose_file_is_missing_answers_not_found(setting) -> None:
    attachment = setting.attach(CUSTOMER)
    setting.storage.files.clear()
    with pytest.raises(ComplaintAttachmentNotFound):
        setting.management.open_attachment(CUSTOMER, setting.complaint.complaint_id, attachment.complaint_attachment_id)
