"""The organization's look (FR-04): its logo and its one main colour, set by the tenant admin.

- The logo: a PNG, JPEG or WebP image of at most 1 MB. Its type is read from the first bytes of
  the content (its signature), never from a name or a header the browser sent. Each upload gets
  a new id, so its public address (`TENANT_LOGO_ROUTE`) changes with it and can be cached forever.
  It is shown on the login page, beside the organization's name in the interface, and in its emails.
- The main colour: `#RRGGBB`, kept in capitals. White text must stay readable on it (contrast of
  at least 4.5:1, WCAG AA), since buttons write white on the main colour. The dark theme derives a
  lighter shade from it in the browser (`applyTenantBrandingToCssVariables.ts`).

Both are empty until the tenant admin sets them; the platform's look is used meanwhile.
"""

import re
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Final
from uuid import UUID

from core_service.tenant_setup.tenant_setup_domain_errors import TenantBrandColorInvalid, TenantBrandColorTooLight

MAXIMUM_TENANT_LOGO_SIZE_IN_BYTES: Final = 1024 * 1024
MINIMUM_CONTRAST_WITH_WHITE: Final = 4.5
TENANT_LOGO_ROUTE: Final = "/public/tenants/{tenant_slug}/logos/{logo_id}"
_BRAND_COLOR_PATTERN: Final = re.compile(r"^#[0-9A-F]{6}$")


class TenantLogoFileType(StrEnum):
    PNG = "png"
    JPEG = "jpeg"
    WEBP = "webp"

    @property
    def content_type(self) -> str:
        return f"image/{self.value}"


def detect_tenant_logo_file_type(content: bytes) -> TenantLogoFileType | None:
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return TenantLogoFileType.PNG
    if content.startswith(b"\xff\xd8\xff"):
        return TenantLogoFileType.JPEG
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return TenantLogoFileType.WEBP
    return None


@dataclass(frozen=True, slots=True)
class TenantLogo:
    logo_id: UUID
    file_type: TenantLogoFileType

    @property
    def file_key(self) -> str:
        return tenant_logo_file_key(self.logo_id)


def tenant_logo_file_key(logo_id: UUID) -> str:
    return f"tenant-branding/logos/{logo_id}"


@dataclass(frozen=True, slots=True)
class TenantBranding:
    logo: TenantLogo | None = None
    brand_color: str | None = None


@dataclass(frozen=True, slots=True)
class StoredTenantBranding:
    branding: TenantBranding
    revised_at: datetime | None  # None until the tenant admin first changes it
    revised_by_account_id: UUID | None


def contrast_ratio(first_color: str, second_color: str) -> float:
    """WCAG 2 contrast between two `#RRGGBB` colours, from 1 (the same) to 21 (black on white)."""
    lighter, darker = sorted((_relative_luminance(first_color), _relative_luminance(second_color)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def checked_brand_color(brand_color: str | None) -> str | None:
    """The colour in capitals, or None for the platform's; refused when malformed or too light for white text."""
    if brand_color is None:
        return None
    color = brand_color.strip().upper()
    if not _BRAND_COLOR_PATTERN.match(color):
        raise TenantBrandColorInvalid(brand_color)
    ratio = contrast_ratio(color, "#FFFFFF")
    if ratio < MINIMUM_CONTRAST_WITH_WHITE:
        raise TenantBrandColorTooLight(color, ratio, MINIMUM_CONTRAST_WITH_WHITE)
    return color


def _relative_luminance(color: str) -> float:
    def channel(hex_pair: str) -> float:
        value = int(hex_pair, 16) / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (channel(color[index:index + 2]) for index in (1, 3, 5))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue
