from uuid import UUID

from core_service.domain_rule_violation import DomainRuleViolation


class PriorityLevelSetInvalid(DomainRuleViolation):
    """The tenant's levels would break one rule of the set. `reason_code` says which (the frontend translates it)."""

    def __init__(self, reason_code: str, message: str) -> None:
        super().__init__(message, {"reason": reason_code})
        self.reason_code = reason_code


class PriorityLevelNotFound(DomainRuleViolation):
    def __init__(self, priority_level_id: UUID) -> None:
        super().__init__("No priority level with this id.", {"priority_level_id": str(priority_level_id)})


class DepartmentNotFound(DomainRuleViolation):
    def __init__(self, department_id: UUID) -> None:
        super().__init__("No department with this id.", {"department_id": str(department_id)})


class DepartmentNameTaken(DomainRuleViolation):
    """Another active department already has this name in `language` ("ar" or "en")."""

    def __init__(self, language: str) -> None:
        super().__init__("Another active department already has this name.", {"language": language})


class ComplaintTypeNotFound(DomainRuleViolation):
    def __init__(self, complaint_type_id: UUID) -> None:
        super().__init__("No complaint type with this id.", {"complaint_type_id": str(complaint_type_id)})


class ComplaintTypeNameTaken(DomainRuleViolation):
    """Another active type of the same department already has this name in `language` ("ar" or "en") (D17)."""

    def __init__(self, language: str) -> None:
        super().__init__("Another active complaint type of this department already has this name.", {"language": language})


class ComplaintTypeDepartmentNotAssignable(DomainRuleViolation):
    """An active complaint type goes only in an active department of the tenant (D17)."""

    def __init__(self, department_id: UUID) -> None:
        super().__init__("Choose an active department.", {"department_id": str(department_id)})


class ComplaintTypePriorityLevelNotAssignable(DomainRuleViolation):
    """An active complaint type carries only an active priority level of the tenant (D17)."""

    def __init__(self, priority_level_id: UUID) -> None:
        super().__init__("Choose an active priority level.", {"priority_level_id": str(priority_level_id)})


class ComplaintTypeNotSelectable(DomainRuleViolation):
    """The chosen type is unknown, stopped, or in a stopped department (D17): the customer chooses again."""

    def __init__(self, complaint_type_id: UUID) -> None:
        super().__init__("This complaint type cannot be chosen.", {"complaint_type_id": str(complaint_type_id)})


class TenantTimeZoneUnknown(DomainRuleViolation):
    """The organization's time zone must be an IANA name the server knows, such as "Asia/Damascus" (step 7b)."""

    def __init__(self, time_zone: str) -> None:
        super().__init__("Unknown time zone.", {"time_zone": time_zone})


class TenantBrandColorInvalid(DomainRuleViolation):
    """The main colour is written `#RRGGBB` (FR-04)."""

    def __init__(self, brand_color: str) -> None:
        super().__init__("The colour must be written #RRGGBB.", {"brand_color": brand_color})


class TenantBrandColorTooLight(DomainRuleViolation):
    """White text on the main colour would be hard to read (FR-04): contrast under 4.5:1 (WCAG AA)."""

    def __init__(self, brand_color: str, contrast_ratio: float, minimum_contrast_ratio: float) -> None:
        super().__init__(
            "White text is not readable enough on this colour.",
            {"brand_color": brand_color, "contrast_ratio": round(contrast_ratio, 2), "minimum_contrast_ratio": minimum_contrast_ratio},
        )


class TenantLogoTooLarge(DomainRuleViolation):
    def __init__(self, maximum_size_in_bytes: int) -> None:
        super().__init__("The logo is larger than allowed.", {"maximum_size_in_bytes": maximum_size_in_bytes})


class TenantLogoTypeNotAllowed(DomainRuleViolation):
    """Only PNG, JPEG and WebP images, told by their content (FR-04)."""

    def __init__(self) -> None:
        super().__init__("The logo must be a PNG, JPEG or WebP image.")


class TenantLogoNotFound(DomainRuleViolation):
    """No logo, or not the current one: an old logo's address stops working when it is replaced or removed."""

    def __init__(self, logo_id: UUID) -> None:
        super().__init__("No current logo with this id.", {"logo_id": str(logo_id)})
