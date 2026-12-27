"""The file types a complaint can carry (FR-30): JPEG and PNG images, PDF, Word (DOCX) and Excel (XLSX).

Sprint 1 (account management): only the values, which the table definition stores (the schema stays whole).
Telling a file's type from its first bytes, and each type's content type and extensions, return with
attachments (Sprint 3).
"""

from enum import StrEnum


class ComplaintAttachmentFileType(StrEnum):
    JPEG = "jpeg"
    PNG = "png"
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
