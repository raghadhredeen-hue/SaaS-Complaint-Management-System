"""Tenant Resolver (ADR-002): which tenant a request is for, refused in one place when it may not be used."""

from uuid import uuid4

import pytest

from core_service.tenant_resolver.tenant_directory_entry import TenantAccessStatus, TenantDirectoryEntry
from core_service.tenant_resolver.tenant_resolver import TenantResolver
from core_service.tenant_resolver.tenant_resolver_domain_errors import (
    TenantAccessRefused,
    TenantMismatch,
    TenantNotFound,
    TenantNotIdentified,
)

NORTH = TenantDirectoryEntry(uuid4(), "north-telecom", "North", "tenant_north_telecom", TenantAccessStatus.ACTIVE)
SOUTH = TenantDirectoryEntry(uuid4(), "south-bank", "South", "tenant_south_bank", TenantAccessStatus.ACTIVE)
SUSPENDED = TenantDirectoryEntry(uuid4(), "closed-shop", "Closed", "tenant_closed_shop", TenantAccessStatus.SUSPENDED)
PENDING = TenantDirectoryEntry(uuid4(), "new-clinic", "New", "tenant_new_clinic", TenantAccessStatus.PENDING_APPROVAL)


class Directory:
    def find_tenant_by_slug(self, tenant_slug):
        return next((entry for entry in (NORTH, SOUTH, SUSPENDED, PENDING) if entry.tenant_slug == tenant_slug), None)

    def find_tenant_by_id(self, tenant_id):
        return next((entry for entry in (NORTH, SOUTH, SUSPENDED, PENDING) if entry.tenant_id == tenant_id), None)

    def list_tenants(self):
        return [NORTH, SOUTH, SUSPENDED, PENDING]


resolver = TenantResolver(Directory())


def test_the_token_tenant_wins_and_gives_the_tenant_database() -> None:
    resolved = resolver.resolve(tenant_slug=None, tenant_id=NORTH.tenant_id)

    assert (resolved.tenant_slug, resolved.database_name) == ("north-telecom", "tenant_north_telecom")


def test_without_a_token_the_subdomain_or_header_names_the_tenant() -> None:
    assert resolver.resolve(tenant_slug="south-bank", tenant_id=None).tenant_id == SOUTH.tenant_id


def test_a_token_of_one_tenant_sent_to_another_tenant_is_refused() -> None:
    with pytest.raises(TenantMismatch):
        resolver.resolve(tenant_slug="south-bank", tenant_id=NORTH.tenant_id)


@pytest.mark.parametrize(("tenant_slug", "access_status"), [("closed-shop", "suspended"), ("new-clinic", "pending_approval")])
def test_a_suspended_tenant_or_one_waiting_for_approval_is_refused_with_its_status(tenant_slug, access_status) -> None:
    with pytest.raises(TenantAccessRefused) as refused:
        resolver.resolve(tenant_slug=tenant_slug, tenant_id=None)

    assert refused.value.details == {"access_status": access_status}  # the login page says which


def test_an_unknown_tenant_and_a_request_naming_none_are_refused() -> None:
    with pytest.raises(TenantNotFound):
        resolver.resolve(tenant_slug="nowhere", tenant_id=None)
    with pytest.raises(TenantNotIdentified):
        resolver.resolve(tenant_slug=None, tenant_id=None)
