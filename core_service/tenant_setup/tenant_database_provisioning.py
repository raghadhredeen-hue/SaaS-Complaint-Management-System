"""`TenantDatabaseProvisioning`: a new tenant gets its own database, migrated and seeded, then a directory entry (FR-01, ADR-001).

Steps, in this order so a half-provisioned tenant is never reachable:
1. create the database `tenant_<slug>` (`TenantSlugTaken` when it exists already);
2. run every tenant migration on it;
3. seed the tenant defaults (`seed_tenant_defaults`), each checked by the same
   rules as an admin's edit;
4. add its first accounts, when the caller gives them (`add_first_accounts`: the tenant
   admin of FR-01), in a unit of work of the new tenant, so their domain events (the
   invitation email) are handled as in a request;
5. register the tenant in the directory database (the caller commits).
If step 2, 3 or 4 fails, the new database is dropped again, so its slug stays free.
"""

import re
from collections.abc import Callable
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import Session

from connection_pooler import ConnectionPooler

from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventSubscriptions
from core_service.repositories.directory_db.tenant_directory_repository import TenantDirectoryWriter
from core_service.repositories.tenant_setup.ai_analysis_settings_repository import (
    SqlAlchemyAiAnalysisSettingsRepository,
)
from core_service.tenant_resolver.tenant_directory_entry import (
    TenantAccessStatus,
    TenantDirectoryEntry,
    TenantRegistrationSource,
)
from core_service.tenant_setup.ai_analysis_settings import (
    DEFAULT_CLASSIFICATION_CONFIDENCE_THRESHOLD,
    AiAnalysisSettings,
)
from core_service.repositories.tenant_database_session import (
    DomainEventSubscriptionsFactory,
    TenantUnitOfWork,
    tenant_unit_of_work,
)
from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository
from core_service.repositories.tenant_setup.tenant_profile_repository import SqlAlchemyTenantProfileRepository
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver_domain_errors import TenantSlugInvalid, TenantSlugTaken
from core_service.tenant_setup.priority_level import default_priority_levels
from core_service.tenant_setup.priority_level_set_validation import PriorityLevelSetValidator
from core_service.tenant_setup.tenant_profile import DEFAULT_TENANT_TIME_ZONE, TenantProfile
from core_service.tenant_setup.tenant_schema_migration_runner import upgrade_tenant_database
from core_service.tenant_file_storage.local_volume_tenant_file_storage import LocalVolumeTenantFileStorage
from core_service.repositories.tenant_setup.tenant_branding_repository import SqlAlchemyTenantBrandingRepository
from core_service.tenant_setup.tenant_branding import (
    MAXIMUM_TENANT_LOGO_SIZE_IN_BYTES,
    TenantBranding,
    TenantLogo,
    TenantLogoFileType,
    detect_tenant_logo_file_type,
    tenant_logo_file_key,
)
from core_service.tenant_setup.tenant_setup_domain_errors import TenantLogoTooLarge, TenantLogoTypeNotAllowed

TENANT_SLUG_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,38}[a-z0-9]$")


def tenant_database_name_for(tenant_slug: str) -> str:
    if not TENANT_SLUG_PATTERN.fullmatch(tenant_slug):
        raise TenantSlugInvalid("A tenant slug is 3 to 40 lowercase letters, digits or hyphens, starting with a letter.")
    return f"tenant_{tenant_slug.replace('-', '_')}"


def seed_tenant_defaults(
    tenant_database_session: Session, registered_name: str, time_zone: str = DEFAULT_TENANT_TIME_ZONE
) -> None:
    """The defaults every new tenant starts with: High / Medium / Low, the default classification threshold,
    and a profile named after the registered name until the tenant admin fills in the form (FR-08), in the
    time zone chosen at creation (step 7b). Not a revision by the tenant admin: `revised_at` stays empty."""
    levels = default_priority_levels()
    PriorityLevelSetValidator().ensure_valid(levels)
    SqlAlchemyPriorityLevelRepository(tenant_database_session).save_priority_level_set(levels)
    SqlAlchemyAiAnalysisSettingsRepository(tenant_database_session).save_ai_analysis_settings(
        AiAnalysisSettings(DEFAULT_CLASSIFICATION_CONFIDENCE_THRESHOLD)
    )
    SqlAlchemyTenantProfileRepository(tenant_database_session).save_tenant_profile(
        TenantProfile(organization_name_ar=registered_name, organization_name_en=registered_name, time_zone=time_zone),
        revised_at=None,
        revised_by_account_id=None,
    )


FirstAccountsAddition = Callable[[TenantUnitOfWork, ResolvedTenant], None]


def _no_domain_event_subscriptions(_session: Session, _tenant: ResolvedTenant) -> DomainEventSubscriptions:
    return DomainEventSubscriptions()


class TenantDatabaseProvisioning:
    def __init__(
        self,
        postgresql_admin_url: str,
        connection_pooler: ConnectionPooler,
        build_domain_event_subscriptions: DomainEventSubscriptionsFactory = _no_domain_event_subscriptions,
        tenant_file_storage_directory: str | None = None,
    ) -> None:
        self._postgresql_admin_url = postgresql_admin_url
        self._connection_pooler = connection_pooler
        self._build_domain_event_subscriptions = build_domain_event_subscriptions
        self._tenant_file_storage_directory = tenant_file_storage_directory

    def provision_tenant(
        self,
        tenant_slug: str,
        display_name: str,
        tenant_directory_writer: TenantDirectoryWriter,
        *,
        access_status: TenantAccessStatus = TenantAccessStatus.ACTIVE,
        registration_source: TenantRegistrationSource = TenantRegistrationSource.SUPER_ADMIN,
        add_first_accounts: FirstAccountsAddition | None = None,
        time_zone: str = DEFAULT_TENANT_TIME_ZONE,
        initial_logo: object | None = None,
    ) -> TenantDirectoryEntry:
        database_name = tenant_database_name_for(tenant_slug)
        self._create_database(database_name)
        entry = TenantDirectoryEntry(uuid4(), tenant_slug, display_name, database_name, access_status, registration_source)
        tenant = ResolvedTenant(entry.tenant_id, tenant_slug, database_name, display_name)
        try:
            upgrade_tenant_database(self._connection_pooler.tenant_database_url(database_name))
            with self._connection_pooler.session_for_tenant(tenant) as tenant_session, tenant_session.begin():
                seed_tenant_defaults(tenant_session, display_name, time_zone)
                if initial_logo is not None:
                    content = getattr(initial_logo, "content")
                    file_type = detect_tenant_logo_file_type(content)
                    if file_type is None:
                        raise TenantLogoTypeNotAllowed()
                    if len(content) > MAXIMUM_TENANT_LOGO_SIZE_IN_BYTES:
                        raise TenantLogoTooLarge(MAXIMUM_TENANT_LOGO_SIZE_IN_BYTES)
                    if self._tenant_file_storage_directory is None:
                        raise RuntimeError("Tenant file storage is not configured.")
                    logo = TenantLogo(uuid4(), file_type)
                    storage = LocalVolumeTenantFileStorage(self._tenant_file_storage_directory, entry.tenant_id)
                    storage.save_file(tenant_logo_file_key(logo.logo_id), content)
                    SqlAlchemyTenantBrandingRepository(tenant_session).save_tenant_branding(
                        TenantBranding(logo=logo),
                        revised_at=None,
                        revised_by_account_id=None,
                    )
            if add_first_accounts is not None:
                with tenant_unit_of_work(self._connection_pooler, tenant, self._build_domain_event_subscriptions) as unit:
                    add_first_accounts(unit, tenant)
        except BaseException:
            self._drop_database(database_name)
            raise
        return tenant_directory_writer.register_tenant(entry)

    def _create_database(self, database_name: str) -> None:
        # `database_name` comes from `tenant_database_name_for`, so it is a safe identifier.
        try:
            self._run_as_admin(f'CREATE DATABASE "{database_name}"')
        except ProgrammingError as error:
            if "already exists" in str(error.orig):
                raise TenantSlugTaken() from error
            raise

    def drop_tenant_database(self, database_name: str) -> None:
        """Closes its connections, then drops it (a rejected registration, step 7b)."""
        self._drop_database(database_name)

    def _drop_database(self, database_name: str) -> None:
        self._connection_pooler.dispose_engine_of(database_name)
        self._run_as_admin(f'DROP DATABASE IF EXISTS "{database_name}" WITH (FORCE)')

    def _run_as_admin(self, statement: str) -> None:
        admin_engine = create_engine(self._postgresql_admin_url, isolation_level="AUTOCOMMIT")
        try:
            with admin_engine.connect() as connection:
                connection.execute(text(statement))
        finally:
            admin_engine.dispose()
