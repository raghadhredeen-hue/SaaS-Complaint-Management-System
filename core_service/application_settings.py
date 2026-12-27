"""`ApplicationSettings`: every setting of Core Service, read once from the environment.

Required: DIRECTORY_DATABASE_URL, TENANT_DATABASE_URL_TEMPLATE (with
`{database_name}`), ACCESS_TOKEN_SIGNING_KEY (32+ characters). Optional
settings have a default, or switch a feature to its disabled implementation
(no broker: events are not published), which the log says at start-up.
SMTP_HOST is needed only by the email relay process: without it, queued emails
stay `pending` in the outbox until it is set. TENANT_FILE_STORAGE_DIRECTORY is
where the complaints' attachments are kept, one folder per tenant (default:
`tenant-files` in the working directory; a volume in deployment).
DOCUMENT_DATABASE_URL is the MongoDB of the complaint form (FR-09), one collection
pair per tenant in the database DOCUMENT_DATABASE_NAME (default `complaint_forms`):
the HTTP API and `make migrate-all-tenant-databases` need it, the other processes do not.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING
from urllib.parse import urlencode

if TYPE_CHECKING:
    from core_service.authentication.login_portal import LoginPortal


@dataclass(frozen=True, slots=True)
class ApplicationSettings:
    directory_database_url: str
    tenant_database_url_template: str
    access_token_signing_key: str
    postgresql_admin_url: str | None = None
    access_token_lifetime: timedelta = timedelta(hours=8)
    maximum_open_tenant_engines: int = 50
    platform_domain: str | None = None
    message_broker_url: str | None = None
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    email_sender_address: str = "no-reply@localhost"
    customer_portal_url_template: str = "http://localhost:5173"
    cors_allowed_origins: tuple[str, ...] = ("http://localhost:5173",)
    tenant_file_storage_directory: str = "tenant-files"
    document_database_url: str | None = None
    document_database_name: str = "complaint_forms"

    @classmethod
    def from_environment(cls, environment: Mapping[str, str] = os.environ) -> "ApplicationSettings":
        def optional(name: str) -> str | None:
            return environment.get(name) or None

        return cls(
            directory_database_url=environment["DIRECTORY_DATABASE_URL"],
            tenant_database_url_template=environment["TENANT_DATABASE_URL_TEMPLATE"],
            access_token_signing_key=environment["ACCESS_TOKEN_SIGNING_KEY"],
            postgresql_admin_url=optional("POSTGRESQL_ADMIN_URL"),
            access_token_lifetime=timedelta(minutes=int(environment.get("ACCESS_TOKEN_LIFETIME_MINUTES", "480"))),
            maximum_open_tenant_engines=int(environment.get("MAX_OPEN_TENANT_ENGINES", "50")),
            platform_domain=optional("PLATFORM_DOMAIN"),
            message_broker_url=optional("MESSAGE_BROKER_URL"),
            smtp_host=optional("SMTP_HOST"),
            smtp_port=int(environment.get("SMTP_PORT", "587")),
            smtp_username=optional("SMTP_USERNAME"),
            smtp_password=optional("SMTP_PASSWORD"),
            email_sender_address=environment.get("EMAIL_SENDER_ADDRESS", "no-reply@localhost"),
            customer_portal_url_template=environment.get("CUSTOMER_PORTAL_URL_TEMPLATE", "http://localhost:5173"),
            cors_allowed_origins=tuple(
                origin.strip()
                for origin in environment.get("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",")
                if origin.strip()
            ),
            tenant_file_storage_directory=environment.get("TENANT_FILE_STORAGE_DIRECTORY", "tenant-files"),
            document_database_url=optional("DOCUMENT_DATABASE_URL"),
            document_database_name=environment.get("DOCUMENT_DATABASE_NAME", "complaint_forms"),
        )

    def required_document_database_url(self) -> str:
        if not self.document_database_url:
            raise RuntimeError("DOCUMENT_DATABASE_URL is required: the complaint form (FR-09) is kept in MongoDB.")
        return self.document_database_url

    def customer_complaint_url(self, tenant_slug: str, complaint_id: object) -> str:
        """The customer's complaints list with this complaint's timeline open (there is no separate details page).

        `CUSTOMER_PORTAL_URL_TEMPLATE` may contain `{tenant_slug}` (one subdomain per tenant).
        """
        return f"{self._web_frontend_url(tenant_slug)}/my-complaints?complaint={complaint_id}"

    def staff_complaint_url(self, tenant_slug: str, complaint_id: object) -> str:
        """The staff workspace's complaints list with this complaint open. The same web frontend serves both."""
        return f"{self._web_frontend_url(tenant_slug)}/workspace/complaints?complaint={complaint_id}"

    def customer_portal_url(self, tenant_slug: str) -> str:
        """Where a customer lands after logging in: their complaints (the welcome email of FR-38 links here)."""
        return f"{self._web_frontend_url(tenant_slug)}/my-complaints"

    def password_reset_url(self, tenant_slug: str, password_reset_token: str, login_portal: "LoginPortal") -> str:
        """The page that sets a new password (FR-27). It names the tenant too, for addresses without a tenant subdomain,
        and the login page of the account, where its «دخول» button leads."""
        query = urlencode({"tenant": tenant_slug, "token": password_reset_token, "portal": str(login_portal)})
        return f"{self._web_frontend_url(tenant_slug)}/password-reset/confirm?{query}"

    def employee_set_password_url(self, tenant_slug: str, set_password_token: str) -> str:
        """A new employee's first password (FR-06): the same page, which then welcomes them (`welcome=1`)."""
        query = urlencode({"tenant": tenant_slug, "token": set_password_token, "welcome": "1", "portal": "employees"})
        return f"{self._web_frontend_url(tenant_slug)}/password-reset/confirm?{query}"

    def tenant_admin_set_password_url(self, tenant_slug: str, set_password_token: str) -> str:
        """A new organization's tenant admin's first password (FR-01): the same page, then the tenant admin's login page."""
        query = urlencode({"tenant": tenant_slug, "token": set_password_token, "welcome": "1", "portal": "tenant_admin"})
        return f"{self._web_frontend_url(tenant_slug)}/password-reset/confirm?{query}"

    def tenant_login_url(self, tenant_slug: str) -> str:
        """The tenant admin's login page (FR-01: the approval email goes to the tenant admin). It names the tenant in the
        path, for addresses without a subdomain."""
        return f"{self._web_frontend_url(tenant_slug)}/login/{tenant_slug}/admin"

    def tenant_api_url(self, tenant_slug: str, api_path: str) -> str:
        """An API address on the organization's own web address (`/api` goes to Core Service): its logo in emails (FR-04)."""
        return f"{self._web_frontend_url(tenant_slug)}{api_path}"

    def _web_frontend_url(self, tenant_slug: str) -> str:
        return self.customer_portal_url_template.format(tenant_slug=tenant_slug)
