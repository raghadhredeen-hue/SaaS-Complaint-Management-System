"""The organization's look on PostgreSQL (FR-04, TEST_POSTGRESQL_ADMIN_URL; skipped otherwise).

- Every tenant database has the one branding row, empty: the platform's look.
- The database keeps the colour's form and a logo's type with its id.

Sprint 1 (account management): saving a change with its audit entry, and a new logo's address in the emails,
return with editing the look (FR-04, Sprint 2).
"""


import pytest

pytestmark = pytest.mark.requires_tenant_database


def test_a_new_tenant_has_the_platform_s_look(tenant_database_session) -> None:
    from core_service.tenant_setup.tenant_branding import TenantBranding
    from core_service.repositories.tenant_setup.tenant_branding_repository import SqlAlchemyTenantBrandingRepository

    stored = SqlAlchemyTenantBrandingRepository(tenant_database_session).get_tenant_branding()

    assert stored.branding == TenantBranding() and stored.revised_at is None


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [
        ("UPDATE tenant_branding SET brand_color = '#1e3a8a'", "tenant_branding_brand_color_format"),
        ("UPDATE tenant_branding SET logo_id = gen_random_uuid()", "tenant_branding_logo_has_a_type"),
        ("INSERT INTO tenant_branding (tenant_branding_id) VALUES (2)", "tenant_branding_single_row"),
    ],
    ids=["lowercase_colour", "logo_without_type", "second_row"],
)
def test_the_database_keeps_the_rules(tenant_database_session, statement, constraint) -> None:
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError, match=constraint), tenant_database_session.begin_nested():
        tenant_database_session.execute(text(statement))
