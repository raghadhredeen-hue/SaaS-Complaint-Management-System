"""`LocalVolumeTenantFileStorage`: one tenant's files in a directory of the server (a Docker volume in deployment).

Layout: `<TENANT_FILE_STORAGE_DIRECTORY>/<tenant id>/<file key>`. A file is
written to a temporary name and then renamed, so a reader never sees half a
file. Keys are checked: only letters, digits, `-`, `_` and `/` between parts,
so a key can never leave the tenant's directory.
"""

import os
import re
import tempfile
from pathlib import Path
from typing import BinaryIO
from uuid import UUID

from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileNotFound

_FILE_KEY_PATTERN = re.compile(r"[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*")


class LocalVolumeTenantFileStorage:
    def __init__(self, storage_directory: str | Path, tenant_id: UUID) -> None:
        self._tenant_directory = Path(storage_directory) / str(tenant_id)

    def save_file(self, file_key: str, content: bytes) -> None:
        path = self._path_of(file_key)
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(dir=path.parent, prefix=".uploading-")
        try:
            with os.fdopen(descriptor, "wb") as temporary_file:
                temporary_file.write(content)
            os.replace(temporary_name, path)
        except BaseException:
            Path(temporary_name).unlink(missing_ok=True)
            raise

    def open_file(self, file_key: str) -> BinaryIO:
        try:
            return self._path_of(file_key).open("rb")
        except FileNotFoundError as error:
            raise TenantFileNotFound(file_key) from error

    def delete_file(self, file_key: str) -> None:
        self._path_of(file_key).unlink(missing_ok=True)

    def _path_of(self, file_key: str) -> Path:
        if not _FILE_KEY_PATTERN.fullmatch(file_key):
            raise ValueError(f"Not a valid file key: {file_key!r}")
        return self._tenant_directory / file_key
