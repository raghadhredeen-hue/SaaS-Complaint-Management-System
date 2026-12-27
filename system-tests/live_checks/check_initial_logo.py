"""How the server answers bad initial-logo inputs, when the platform administrator creates an organization and when
an organization registers itself: each refusal leaves no tenant database behind. Runs after check_rehearsal.py
(the platform administrator exists). Usage: python check_initial_logo.py
"""

import base64

from live_check_common import CheckResults, call, database_exists, platform_access_token

results = CheckResults("initial logo")
token = platform_access_token()
ADMIN = {"tenant_admin_display_name": "تجربة", "tenant_admin_email": "admin@logo-check.test", "tenant_admin_preferred_language": "ar"}
PNG_HEADER = b"\x89PNG\r\n\x1a\n"


def creation_case(slug: str, logo: dict, expected_status: int, expected_error_code: str | None, database_left: bool):
    def run() -> None:
        status, body = call("POST", "/api/v1/platform/tenants",
                            {"display_name": "فحص الشعار", "tenant_slug": slug, **ADMIN, **logo}, token=token, tenant=None)
        assert status == expected_status, (status, body)
        if expected_error_code:
            assert body["error_code"] == expected_error_code, body
        tenant_database = "tenant_" + slug.replace("-", "_")
        assert database_exists(tenant_database) is database_left, f"{tenant_database} left: {database_exists(tenant_database)}"
    return run


results.run("invalid base64 → 422 request_invalid, no database", creation_case(
    "logo-check-bad", {"initial_logo_file_name": "x.png", "initial_logo_content_base64": "@@not base64@@"},
    422, "request_invalid", False))
results.run("not an image → 415, no database", creation_case(
    "logo-check-text", {"initial_logo_file_name": "x.png",
                        "initial_logo_content_base64": base64.b64encode(b"hello, not an image").decode()},
    415, None, False))
results.run("2 MB → 413, no database", creation_case(
    "logo-check-big", {"initial_logo_file_name": "x.png",
                       "initial_logo_content_base64": base64.b64encode(PNG_HEADER + b"\0" * 2_000_000).decode()},
    413, None, False))
results.run("file name without content → 201, created without a logo", creation_case(
    "logo-check-half", {"initial_logo_file_name": "x.png"}, 201, None, True))


def public_registration_with_bad_base64() -> None:
    status, body = call("POST", "/api/v1/tenant-registrations", {
        "display_name": "فحص", "tenant_slug": "logo-check-public", **ADMIN, "tenant_admin_email": "p@logo-check.test",
        "password": "Logo-Check-2026", "initial_logo_file_name": "x.png", "initial_logo_content_base64": "%%%",
    }, tenant=None)
    assert (status, body["error_code"]) == (422, "request_invalid"), (status, body)
    assert not database_exists("tenant_logo_check_public")


results.run("public registration with bad base64 → 422, no database", public_registration_with_bad_base64)
results.finish()
