"""In-memory attachments (FR-30) and an in-memory tenant file storage, for tests without PostgreSQL or a disk.

Sprint 2 (platform administration and tenant setup): the file storage only, for the organization's logo (FR-04);
the in-memory attachments return with Sprint 3.
"""

import io

from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileNotFound


class InMemoryTenantFileStorage:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    def save_file(self, file_key: str, content: bytes) -> None:
        self.files[file_key] = content

    def open_file(self, file_key: str):
        if file_key not in self.files:
            raise TenantFileNotFound(file_key)
        return io.BytesIO(self.files[file_key])

    def delete_file(self, file_key: str) -> None:
        self.files.pop(file_key, None)
