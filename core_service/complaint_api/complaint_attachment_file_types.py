"""The file types a complaint can carry (FR-30): JPEG and PNG images, PDF, Word (DOCX) and Excel (XLSX).

The type is read from the first bytes of the content (its signature), and the
name's extension must say the same type: a renamed program is refused, and a
file is always served with the type of what it really contains. DOCX and XLSX
are ZIP archives; their type is told by the part the archive names
(`word/document.xml` or `xl/workbook.xml`), read without extracting anything.
"""

import io
import zipfile
from enum import StrEnum


class ComplaintAttachmentFileType(StrEnum):
    JPEG = "jpeg"
    PNG = "png"
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"

    @property
    def content_type(self) -> str:
        return _CONTENT_TYPES[self]

    @property
    def file_extensions(self) -> tuple[str, ...]:
        return _EXTENSIONS[self]


_CONTENT_TYPES = {
    ComplaintAttachmentFileType.JPEG: "image/jpeg",
    ComplaintAttachmentFileType.PNG: "image/png",
    ComplaintAttachmentFileType.PDF: "application/pdf",
    ComplaintAttachmentFileType.DOCX: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ComplaintAttachmentFileType.XLSX: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}

_EXTENSIONS = {
    ComplaintAttachmentFileType.JPEG: (".jpg", ".jpeg"),
    ComplaintAttachmentFileType.PNG: (".png",),
    ComplaintAttachmentFileType.PDF: (".pdf",),
    ComplaintAttachmentFileType.DOCX: (".docx",),
    ComplaintAttachmentFileType.XLSX: (".xlsx",),
}

ALLOWED_COMPLAINT_ATTACHMENT_EXTENSIONS: tuple[str, ...] = tuple(
    extension for file_type in ComplaintAttachmentFileType for extension in file_type.file_extensions
)


def detect_complaint_attachment_file_type(file_name: str, content: bytes) -> ComplaintAttachmentFileType | None:
    """The type both the content and the name's extension agree on; None when they do not, or for any other type."""
    file_type = _type_of_content(content)
    if file_type is None or not file_name.lower().endswith(file_type.file_extensions):
        return None
    return file_type


def _type_of_content(content: bytes) -> ComplaintAttachmentFileType | None:
    if content.startswith(b"\xff\xd8\xff"):
        return ComplaintAttachmentFileType.JPEG
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ComplaintAttachmentFileType.PNG
    if content.startswith(b"%PDF-"):
        return ComplaintAttachmentFileType.PDF
    if content.startswith(b"PK\x03\x04"):
        return _type_of_office_document(content)
    return None


def _type_of_office_document(content: bytes) -> ComplaintAttachmentFileType | None:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            names = set(archive.namelist())
    except zipfile.BadZipFile:
        return None
    if "[Content_Types].xml" not in names:
        return None
    if "word/document.xml" in names:
        return ComplaintAttachmentFileType.DOCX
    if "xl/workbook.xml" in names:
        return ComplaintAttachmentFileType.XLSX
    return None
