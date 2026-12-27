"""The links the emails carry name the organization's login page they lead to (the organization's login pages):
the approval email opens the tenant admin's page; set-password and reset links say which page the account uses."""

from urllib.parse import parse_qs, urlparse

import pytest

from core_service.application_settings import ApplicationSettings
from core_service.authentication.login_portal import LoginPortal

LOCAL = ApplicationSettings("unused", "unused/{database_name}", "unused-signing-key-of-32-characters!")
SUBDOMAINS = ApplicationSettings(
    "unused", "unused/{database_name}", "unused-signing-key-of-32-characters!",
    customer_portal_url_template="https://{tenant_slug}.example.com",
)


def _query(url: str) -> dict[str, str]:
    return {name: values[0] for name, values in parse_qs(urlparse(url).query).items()}


def test_the_approval_email_links_the_tenant_admin_login_page() -> None:
    assert LOCAL.tenant_login_url("north-telecom") == "http://localhost:5173/login/north-telecom/admin"
    assert SUBDOMAINS.tenant_login_url("north-telecom") == "https://north-telecom.example.com/login/north-telecom/admin"


@pytest.mark.parametrize("portal", list(LoginPortal))
def test_a_reset_link_names_the_page_of_the_account(portal) -> None:
    url = LOCAL.password_reset_url("north-telecom", "abc", portal)

    assert urlparse(url).path == "/password-reset/confirm"
    assert _query(url) == {"tenant": "north-telecom", "token": "abc", "portal": portal.value}


def test_an_employee_invitation_link_opens_the_employee_page() -> None:
    url = LOCAL.employee_set_password_url("north-telecom", "abc")

    assert _query(url) == {"tenant": "north-telecom", "token": "abc", "welcome": "1", "portal": "employees"}


def test_a_tenant_admin_invitation_link_opens_the_admin_page() -> None:
    url = SUBDOMAINS.tenant_admin_set_password_url("al-amal", "abc")

    assert url.startswith("https://al-amal.example.com/password-reset/confirm?")
    assert _query(url) == {"tenant": "al-amal", "token": "abc", "welcome": "1", "portal": "tenant_admin"}
