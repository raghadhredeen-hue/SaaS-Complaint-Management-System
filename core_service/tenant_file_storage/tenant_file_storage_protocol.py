"""`TenantFileStorage`: where one tenant's files are kept (FR-30 attachments; the logo of FR-04 later).

Each instance belongs to one tenant, so no use case passes a tenant id and no
tenant can reach another tenant's files. A file is named by a key the use case
builds from ids (`complaints/<complaint id>/<attachment id>`), never by a name a
person typed. Today the files live in a local volume
(`local_volume_tenant_file_storage.py`); object storage (S3-compatible) would be
another implementation of this Protocol, with no change to the use cases.
"""

from typing import BinaryIO, Protocol


class TenantFileNotFound(Exception):
    """The key names no stored file (it was removed, or the volume lost it)."""


class TenantFileStorage(Protocol):
    def save_file(self, file_key: str, content: bytes) -> None:
        """Stores the whole content under the key; an existing file with the key is replaced."""
        ...

    def open_file(self, file_key: str) -> BinaryIO:
        """The stored content to read; the caller closes it. Raises `TenantFileNotFound`."""
        ...

    def delete_file(self, file_key: str) -> None:
        """Removes the file; a key with no file is not an error."""
        ...
