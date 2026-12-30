"""Small real files of each allowed type, and a few that must be refused, for the attachment tests."""

import io
import zipfile

JPEG_CONTENT = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00" + b"\x00" * 32
PNG_CONTENT = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
PDF_CONTENT = b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<<>>\nendobj\n%%EOF\n"
EXECUTABLE_CONTENT = b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 32


def office_document(*part_names: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name in part_names:
            archive.writestr(name, "<xml/>")
    return buffer.getvalue()


DOCX_CONTENT = office_document("[Content_Types].xml", "word/document.xml")
XLSX_CONTENT = office_document("[Content_Types].xml", "xl/workbook.xml")
PLAIN_ZIP_CONTENT = office_document("notes.txt")
