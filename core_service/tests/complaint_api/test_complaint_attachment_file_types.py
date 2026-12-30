import pytest

from core_service.complaint_api.complaint_attachment_file_types import (
    ComplaintAttachmentFileType,
    detect_complaint_attachment_file_type,
)
from core_service.tests.complaint_api.attachment_file_samples import (
    DOCX_CONTENT,
    EXECUTABLE_CONTENT,
    JPEG_CONTENT,
    PDF_CONTENT,
    PLAIN_ZIP_CONTENT,
    PNG_CONTENT,
    XLSX_CONTENT,
)


@pytest.mark.parametrize(("file_name", "content", "expected"), [
    ("فاتورة.jpg", JPEG_CONTENT, ComplaintAttachmentFileType.JPEG),
    ("photo.JPEG", JPEG_CONTENT, ComplaintAttachmentFileType.JPEG),
    ("screen.png", PNG_CONTENT, ComplaintAttachmentFileType.PNG),
    ("receipt.pdf", PDF_CONTENT, ComplaintAttachmentFileType.PDF),
    ("letter.docx", DOCX_CONTENT, ComplaintAttachmentFileType.DOCX),
    ("sheet.xlsx", XLSX_CONTENT, ComplaintAttachmentFileType.XLSX),
])
def test_each_allowed_type_is_read_from_its_content(file_name, content, expected) -> None:
    assert detect_complaint_attachment_file_type(file_name, content) is expected


@pytest.mark.parametrize(("file_name", "content"), [
    ("setup.exe", EXECUTABLE_CONTENT),
    ("invoice.pdf", EXECUTABLE_CONTENT),       # a program renamed to look like a PDF
    ("photo.png", JPEG_CONTENT),               # the extension names another type than the content
    ("archive.docx", PLAIN_ZIP_CONTENT),       # a ZIP that is not a Word document
    ("sheet.xlsx", DOCX_CONTENT),
    ("empty.pdf", b""),
    ("no-extension", PDF_CONTENT),
])
def test_other_files_and_mismatched_names_are_refused(file_name, content) -> None:
    assert detect_complaint_attachment_file_type(file_name, content) is None
