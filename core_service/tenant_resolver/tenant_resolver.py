"""Tenant Resolver (ADR-002): which tenant a request is for, and whether that tenant may be used.

Precedence: the `tenant_id` claim of the access token, else the subdomain
(`{tenant_slug}.{PLATFORM_DOMAIN}`) or the `X-Tenant-Slug` header (local
development and the reverse proxy). When both a token and a subdomain are
present they must name the same tenant. A suspended tenant, or one whose
subscription has expired, is refused here, in one place.
"""

from uuid import UUID

from fastapi import Depends, Request

from core_service.authentication.access_token_dependency import get_access_token_claims
from core_service.authentication.access_token_issuance import AccessTokenClaims
from core_service.repositories.directory_db.tenant_directory_repository import (
    SqlAlchemyTenantDirectoryRepository,
    TenantDirectoryReader,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus
from core_service.tenant_resolver.tenant_resolver_domain_errors import (
    TenantAccessRefused,
    TenantMismatch,
    TenantNotFound,
    TenantNotIdentified,
)

TENANT_SLUG_HEADER = "X-Tenant-Slug"


class TenantResolver:
    def __init__(self, tenant_directory_reader: TenantDirectoryReader) -> None:
        self._tenant_directory_reader = tenant_directory_reader

    def resolve(self, *, tenant_slug: str | None, tenant_id: UUID | None) -> ResolvedTenant:
        if tenant_id is not None:
            entry = self._tenant_directory_reader.find_tenant_by_id(tenant_id)
            if entry is not None and tenant_slug is not None and entry.tenant_slug != tenant_slug:
                raise TenantMismatch()
        elif tenant_slug is not None:
            entry = self._tenant_directory_reader.find_tenant_by_slug(tenant_slug)
        else:
            raise TenantNotIdentified()

        if entry is None:
            raise TenantNotFound()
        if entry.access_status is not TenantAccessStatus.ACTIVE:
            raise TenantAccessRefused(entry.access_status)
        return ResolvedTenant(
            entry.tenant_id, entry.tenant_slug, entry.database_name, entry.display_name, entry.subscription_plan_limit
        )


def tenant_slug_of_request(request: Request, platform_domain: str | None) -> str | None:
    header_slug = request.headers.get(TENANT_SLUG_HEADER)
    if header_slug:
        return header_slug.strip().lower()
    host = (request.headers.get("host") or "").split(":")[0].lower()
    if platform_domain and host.endswith(f".{platform_domain}"):
        return host[: -len(platform_domain) - 1] or None
    return None


def resolve_request_tenant(
    request: Request,
    access_token_claims: AccessTokenClaims | None = Depends(get_access_token_claims),
) -> ResolvedTenant:
    state = request.app.state
    with state.directory_session_factory() as directory_session:
        resolver = TenantResolver(SqlAlchemyTenantDirectoryRepository(directory_session))
        return resolver.resolve(
            tenant_slug=tenant_slug_of_request(request, state.settings.platform_domain),
            tenant_id=access_token_claims.tenant_id if access_token_claims else None,
        )


def resolve_path_tenant(request: Request, tenant_slug: str) -> ResolvedTenant:
    """The tenant a public address names in its path, with the same checks (its logo, FR-04).

    An image in a page or an email is fetched without the `X-Tenant-Slug` header or a token, and on
    localhost without a subdomain, so its address carries the tenant itself.
    """
    with request.app.state.directory_session_factory() as directory_session:
        resolver = TenantResolver(SqlAlchemyTenantDirectoryRepository(directory_session))
        return resolver.resolve(tenant_slug=tenant_slug.strip().lower(), tenant_id=None)
