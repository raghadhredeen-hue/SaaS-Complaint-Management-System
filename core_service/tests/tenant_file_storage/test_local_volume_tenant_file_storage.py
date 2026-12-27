from uuid import uuid4

import pytest

from core_service.tenant_file_storage.local_volume_tenant_file_storage import LocalVolumeTenantFileStorage
from core_service.tenant_file_storage.tenant_file_storage_protocol import TenantFileNotFound


def test_each_tenant_keeps_its_files_in_its_own_folder(tmp_path) -> None:
    first_tenant, second_tenant = uuid4(), uuid4()
    first = LocalVolumeTenantFileStorage(tmp_path, first_tenant)
    second = LocalVolumeTenantFileStorage(tmp_path, second_tenant)

    first.save_file("complaints/a/b", b"first")
    second.save_file("complaints/a/b", b"second")

    assert (tmp_path / str(first_tenant) / "complaints" / "a" / "b").read_bytes() == b"first"
    with first.open_file("complaints/a/b") as content:
        assert content.read() == b"first"
    with second.open_file("complaints/a/b") as content:
        assert content.read() == b"second"


def test_a_saved_file_leaves_no_temporary_file_and_a_deleted_file_is_gone(tmp_path) -> None:
    storage = LocalVolumeTenantFileStorage(tmp_path, uuid4())
    storage.save_file("complaints/c/d", b"content")
    folder = next(tmp_path.iterdir()) / "complaints" / "c"
    assert [path.name for path in folder.iterdir()] == ["d"]

    storage.delete_file("complaints/c/d")
    storage.delete_file("complaints/c/d")  # a second time is not an error
    with pytest.raises(TenantFileNotFound):
        storage.open_file("complaints/c/d")


@pytest.mark.parametrize("key", ["../other-tenant/file", "/etc/passwd", "complaints/../../x", "a//b", "a/b.pdf", ""])
def test_a_key_cannot_leave_the_tenant_folder(tmp_path, key) -> None:
    with pytest.raises(ValueError):
        LocalVolumeTenantFileStorage(tmp_path, uuid4()).save_file(key, b"x")
