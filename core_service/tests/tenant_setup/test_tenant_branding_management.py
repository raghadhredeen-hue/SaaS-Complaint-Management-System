"""The organization's look (FR-04): the main colour readable under white text, and a logo told by its content.

Each change is one locked save and one `TenantBrandingRevised`; a replaced or removed logo's file is deleted
after the commit only; the public address serves the current logo only.
"""

import io
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from core_service.authentication.account_type import AccountType
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_setup.tenant_branding import (
    TenantBranding,
    TenantLogo,
    TenantLogoFileType,
    checked_brand_color,
    contrast_ratio,
    detect_tenant_logo_file_type,
    tenant_logo_file_key,
)
from core_service.tenant_setup.tenant_branding_management import (
    TenantBrandingManagement,
    TenantLogoReading,
    subscribe_replaced_logo_files_deletion,
)
from core_service.tenant_setup.tenant_setup_domain_errors import (
    TenantBrandColorInvalid,
    TenantBrandColorTooLight,
    TenantLogoNotFound,
    TenantLogoTooLarge,
    TenantLogoTypeNotAllowed,
)
from core_service.tenant_setup.tenant_setup_domain_events import TenantBrandingRevised
from core_service.tests.http_test_application import account_with
from core_service.tests.in_memory_repositories.in_memory_complaint_attachment_repository import InMemoryTenantFileStorage
from core_service.tests.in_memory_repositories.in_memory_tenant_branding_repository import InMemoryTenantBrandingRepository

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 32
NOW = datetime(2026, 11, 25, 10, 0, tzinfo=UTC)
ADMIN = account_with(AccountType.TENANT_ADMIN)


@pytest.mark.parametrize(("color", "expected"), [("#5d5d81", "#5D5D81"), (" #1E3A8A ", "#1E3A8A"), (None, None)])
def test_a_dark_enough_colour_is_kept_in_capitals(color, expected) -> None:
    assert checked_brand_color(color) == expected


def test_a_colour_white_text_cannot_be_read_on_is_refused() -> None:
    with pytest.raises(TenantBrandColorTooLight) as refused:
        checked_brand_color("#FFD700")

    assert refused.value.details["minimum_contrast_ratio"] == 4.5
    assert refused.value.details["contrast_ratio"] < 4.5


@pytest.mark.parametrize("color", ["red", "#FFF", "#12345G", "5D5D81", ""])
def test_a_colour_not_written_rrggbb_is_refused(color) -> None:
    with pytest.raises(TenantBrandColorInvalid):
        checked_brand_color(color)


def test_the_contrast_follows_wcag() -> None:
    assert contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21)
    assert contrast_ratio("#777777", "#FFFFFF") == pytest.approx(4.48, abs=0.01)


@pytest.mark.parametrize(
    ("content", "expected"),
    [(PNG, TenantLogoFileType.PNG), (JPEG, TenantLogoFileType.JPEG), (WEBP, TenantLogoFileType.WEBP),
     (b"GIF89a" + b"\x00" * 10, None), (b"<svg xmlns='http://www.w3.org/2000/svg'/>", None), (b"", None)],
    ids=["png", "jpeg", "webp", "gif", "svg", "empty"],
)
def test_the_logo_type_is_read_from_its_content(content, expected) -> None:
    assert detect_tenant_logo_file_type(content) == expected


class Setting:
    def __init__(self, branding: TenantBranding = TenantBranding()) -> None:
        self.repository = InMemoryTenantBrandingRepository(branding)
        self.storage = InMemoryTenantFileStorage()
        self.events: list[TenantBrandingRevised] = []
        subscriptions = DomainEventSubscriptions()
        subscriptions.subscribe_in_transaction(TenantBrandingRevised, self.events.append)
        subscribe_replaced_logo_files_deletion(subscriptions, self.storage)
        self.dispatcher = DomainEventDispatcher(subscriptions)
        self.logo_ids = iter([UUID(int=1), UUID(int=2)])
        self.management = TenantBrandingManagement(
            self.repository, self.storage, self.dispatcher, lambda: NOW, lambda: next(self.logo_ids)
        )


def test_setting_the_colour_saves_it_once_under_a_lock_and_is_audited() -> None:
    setting = Setting()

    branding = setting.management.set_brand_color(ADMIN, "#1e3a8a")
    setting.management.set_brand_color(ADMIN, "#1E3A8A")  # the same colour: nothing to save

    assert branding.brand_color == "#1E3A8A"
    assert setting.repository.stored.revised_by_account_id == ADMIN.account_id and setting.repository.stored.revised_at == NOW
    assert (setting.repository.lock_count, setting.repository.save_count) == (2, 1)
    assert setting.events == [TenantBrandingRevised(ADMIN.account_id, {"brand_color": "#1E3A8A"}, None)]


def test_going_back_to_the_platform_colour() -> None:
    setting = Setting(TenantBranding(brand_color="#1E3A8A"))

    assert setting.management.set_brand_color(ADMIN, None).brand_color is None
    assert setting.events[-1].changed_values == {"brand_color": None}


def test_a_new_logo_replaces_the_old_one_whose_file_goes_after_the_commit() -> None:
    setting = Setting()
    first = setting.management.replace_logo(ADMIN, io.BytesIO(PNG)).logo
    setting.dispatcher.run_after_commit_subscribers()

    second = setting.management.replace_logo(ADMIN, io.BytesIO(WEBP)).logo

    assert first == TenantLogo(UUID(int=1), TenantLogoFileType.PNG)
    assert second == TenantLogo(UUID(int=2), TenantLogoFileType.WEBP)
    assert setting.events[-1] == TenantBrandingRevised(ADMIN.account_id, {"logo_id": str(UUID(int=2))}, UUID(int=1))
    assert set(setting.storage.files) == {tenant_logo_file_key(UUID(int=1)), tenant_logo_file_key(UUID(int=2))}
    setting.dispatcher.run_after_commit_subscribers()
    assert set(setting.storage.files) == {tenant_logo_file_key(UUID(int=2))}


def test_a_rolled_back_replacement_keeps_the_old_file() -> None:
    old = TenantLogo(uuid4(), TenantLogoFileType.PNG)
    setting = Setting(TenantBranding(logo=old))
    setting.storage.save_file(old.file_key, PNG)

    setting.management.replace_logo(ADMIN, io.BytesIO(JPEG))
    setting.dispatcher.discard_after_commit_subscribers()

    assert old.file_key in setting.storage.files


def test_removing_the_logo() -> None:
    old = TenantLogo(uuid4(), TenantLogoFileType.PNG)
    setting = Setting(TenantBranding(logo=old, brand_color="#1E3A8A"))
    setting.storage.save_file(old.file_key, PNG)

    branding = setting.management.remove_logo(ADMIN)
    setting.dispatcher.run_after_commit_subscribers()
    setting.management.remove_logo(ADMIN)  # no logo any more: nothing to save

    assert branding == TenantBranding(logo=None, brand_color="#1E3A8A")
    assert setting.events == [TenantBrandingRevised(ADMIN.account_id, {"logo_id": None}, old.logo_id)]
    assert setting.storage.files == {}


@pytest.mark.parametrize(
    ("content", "error"),
    [(PNG + b"\x00" * (1024 * 1024), TenantLogoTooLarge), (b"GIF89a" + b"\x00" * 10, TenantLogoTypeNotAllowed)],
    ids=["larger_than_1_mb", "not_png_jpeg_or_webp"],
)
def test_a_logo_too_large_or_of_another_type_is_refused_and_nothing_is_stored(content, error) -> None:
    setting = Setting()

    with pytest.raises(error):
        setting.management.replace_logo(ADMIN, io.BytesIO(content))

    assert setting.storage.files == {} and setting.events == [] and setting.repository.save_count == 0


def test_only_the_current_logo_is_served() -> None:
    current = TenantLogo(uuid4(), TenantLogoFileType.JPEG)
    repository = InMemoryTenantBrandingRepository(TenantBranding(logo=current))
    storage = InMemoryTenantFileStorage()
    storage.save_file(current.file_key, JPEG)
    reading = TenantLogoReading(repository, storage)

    logo, content = reading.open_current_logo(current.logo_id)

    assert logo == current and content.read() == JPEG
    with pytest.raises(TenantLogoNotFound):
        reading.open_current_logo(uuid4())
    storage.delete_file(current.file_key)
    with pytest.raises(TenantLogoNotFound):
        reading.open_current_logo(current.logo_id)
