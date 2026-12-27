"""Shared by the live checks: addresses, the work folder, API calls, the tenant login page, SQL on a tenant database.

The live checks drive the running system (web on :5173 proxying /api to the Core Service on :8000) the way a
person does. `run_live_checks.py` starts everything and runs them; a check can also run alone while those
services run.
"""

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

LIVE_CHECKS_DIRECTORY = Path(__file__).resolve().parent
PROJECT_ROOT = LIVE_CHECKS_DIRECTORY.parent.parent
WORK_DIRECTORY = LIVE_CHECKS_DIRECTORY / "work"
MAIL_DIRECTORY = WORK_DIRECTORY / "mail"
SHOT_DIRECTORY = WORK_DIRECTORY / "screenshots"
TENANT_FILES_DIRECTORY = WORK_DIRECTORY / "tenant-files"
LOG_DIRECTORY = WORK_DIRECTORY / "logs"

BASE = "http://localhost:5173"
CORE_PORT, WEB_PORT = 8000, 5173
SMTP_SINK_PORT = int(os.environ.get("LIVE_CHECK_SMTP_PORT", "1026"))  # not 1025, so Mailpit can keep running

for stream in (sys.stdout, sys.stderr):  # Arabic output on a Windows console
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")


def call(method: str, path: str, body=None, token: str | None = None, tenant: str | None = "north-telecom"):
    """An API call through the web server, as the browser makes it. Returns (status, parsed body or None)."""
    headers = {"Content-Type": "application/json"}
    if tenant:
        headers["X-Tenant-Slug"] = tenant
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        BASE + path, method=method, headers=headers, data=json.dumps(body).encode() if body is not None else None
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            raw = response.read()
            return response.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as error:
        raw = error.read()
        try:
            return error.code, (json.loads(raw) if raw else None)
        except ValueError:
            return error.code, raw.decode("utf-8", "replace")


def access_token(email: str, password: str, tenant: str = "north-telecom") -> str:
    status, body = call("POST", "/api/v1/auth/login", {"email": email, "password": password}, tenant=tenant)
    assert status == 200, (status, body)
    return body["access_token"]


def platform_access_token() -> str:
    status, body = call("POST", "/api/v1/platform/auth/login",
                        {"email": "platform.admin@complaints.test", "password": "Platform-Demo-2026"}, tenant=None)
    assert status == 200, (status, body)
    return body["access_token"]


def submit_complaint_by_api(customer_token: str, title: str, description: str, tenant: str = "north-telecom") -> dict:
    """A customer's complaint through the API, on the organization's published form (its required fields answered)."""
    status, form = call("GET", "/api/v1/complaint-form", token=customer_token, tenant=tenant)
    assert status == 200, (status, form)
    answers = {}
    for field in form["fields"]:
        if field["is_required"]:
            answers[field["key"]] = {"number": 1, "date": "2026-01-01"}.get(field["field_type"], "قيمة")
    body = {"complaint_title": title, "complaint_description": description, "form_answers": answers}
    if form["complaint_form_version_id"]:
        body["form_version_id"] = form["complaint_form_version_id"]
    status, submitted = call("POST", "/api/v1/complaints", body, token=customer_token, tenant=tenant)
    assert status == 201, (status, submitted)
    return submitted


LOGIN_PAGE_SUFFIX = {"customers": "", "employees": "/employee", "tenant_admin": "/admin"}


def ui_login(page, email: str, password: str, tenant: str = "north-telecom", portal: str = "customers") -> None:
    """On the organization's own login page for the account: /login/{tenant}, /employee or /admin."""
    page.goto(f"{BASE}/login/{tenant}{LOGIN_PAGE_SUFFIX[portal]}")
    page.get_by_label("البريد الإلكتروني", exact=True).fill(email)
    page.get_by_label("كلمة المرور", exact=True).fill(password)
    page.get_by_role("button", name="دخول", exact=True).click()


def postgresql_engine(database_name: str):
    """An engine on one database of the server in POSTGRESQL_ADMIN_URL (the same server as the tenants)."""
    from sqlalchemy import create_engine
    from sqlalchemy.engine import make_url

    return create_engine(make_url(os.environ["POSTGRESQL_ADMIN_URL"]).set(database=database_name))


def database_exists(database_name: str) -> bool:
    from sqlalchemy import text

    engine = postgresql_engine(make_admin_database_name())
    try:
        with engine.connect() as connection:
            return connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": database_name}
            ).first() is not None
    finally:
        engine.dispose()


def make_admin_database_name() -> str:
    from sqlalchemy.engine import make_url

    return make_url(os.environ["POSTGRESQL_ADMIN_URL"]).database or "postgres"


class CheckResults:
    """PASS / FAIL lines as each check ends, then one RESULT line; the exit code is 0 only when all passed."""

    def __init__(self, title: str) -> None:
        self.title = title
        self.results: list[tuple[str, bool, str]] = []

    def run(self, name: str, action, on_failure=None) -> None:
        try:
            action()
            self.results.append((name, True, ""))
            print("PASS", name, flush=True)
        except Exception as error:  # noqa: BLE001 - a live check reports every failure and goes on
            message = (str(error).splitlines() or [repr(error)])[0][:300] or repr(error)[:300]
            self.results.append((name, False, message))
            print("FAIL", name, "->", message, flush=True)
            if on_failure is not None:
                try:
                    on_failure(len(self.results))
                except Exception:  # noqa: BLE001 - a failure screenshot is best effort
                    pass

    def finish(self) -> None:
        passed = sum(1 for _name, ok, _message in self.results if ok)
        print(f"RESULT {passed}/{len(self.results)} passed ({self.title})", flush=True)
        sys.exit(0 if passed == len(self.results) and self.results else 1)
