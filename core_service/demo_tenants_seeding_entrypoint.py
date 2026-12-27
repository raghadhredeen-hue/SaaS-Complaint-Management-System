"""CLI: provisions every tenant listed in `deployment/demo_tenants.yaml` that does not exist yet (needs POSTGRESQL_ADMIN_URL).

For each new tenant: its database (migrated and seeded with the defaults), its
demo departments, its demo complaint types (D17: each in the department named by `department`, at the
default priority level named by `priority_level`, both by English name), then its demo accounts (an employee
is placed in the department named by `department`, with the default role «موظف» / "Employee"). Tenants that already exist are left
untouched, so the command can be run again safely.

Sprint 2 (platform administration and tenant setup): the demo complaint types are seeded again (FR-31).
"""

import argparse
from pathlib import Path
from uuid import uuid4

import yaml

from core_service.application_settings import ApplicationSettings
from core_service.authentication.account_type import AccountType
from core_service.authentication.password_hashing import hash_password
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
from core_service.background_process_runtime import BackgroundProcessRuntime
from core_service.repositories.authentication.role_repository import SqlAlchemyRoleRepository
from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository
from core_service.repositories.directory_db.tenant_directory_repository import SqlAlchemyTenantDirectoryRepository
from core_service.repositories.tenant_setup.complaint_type_repository import SqlAlchemyComplaintTypeRepository
from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository
from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_setup.complaint_type_editing import ComplaintTypeEditor
from core_service.tenant_setup.department_editing import DepartmentEditor
from core_service.tenant_setup.tenant_database_provisioning import TenantDatabaseProvisioning
from core_service.tenant_setup.tenant_schema_migration_runner import upgrade_directory_database

DEFAULT_DEMO_TENANTS_FILE = Path(__file__).resolve().parents[1] / "deployment" / "demo_tenants.yaml"


def seed_demo_tenants(runtime: BackgroundProcessRuntime, demo_tenants: list[dict]) -> list[str]:
    if not runtime.settings.postgresql_admin_url:
        raise SystemExit("POSTGRESQL_ADMIN_URL is required to create tenant databases.")
    provisioning = TenantDatabaseProvisioning(runtime.settings.postgresql_admin_url, runtime.connection_pooler)
    created: list[str] = []
    for demo_tenant in demo_tenants:
        with runtime.directory_session_factory() as directory_session, directory_session.begin():
            directory = SqlAlchemyTenantDirectoryRepository(directory_session)
            if directory.find_tenant_by_slug(demo_tenant["tenant_slug"]) is not None:
                continue
            entry = provisioning.provision_tenant(demo_tenant["tenant_slug"], demo_tenant["display_name"], directory)
        tenant = ResolvedTenant(entry.tenant_id, entry.tenant_slug, entry.database_name, entry.display_name)
        with runtime.unit_of_work_for(tenant) as unit:
            department_editor = DepartmentEditor(SqlAlchemyDepartmentRepository(unit.session))
            department_id_by_name_en = {
                department["name_en"]: department_editor.define_department(**department).department_id
                for department in demo_tenant.get("departments", [])
            }
            define_demo_complaint_types(unit.session, demo_tenant.get("complaint_types", []), department_id_by_name_en)
            accounts = SqlAlchemyUserAccountRepository(unit.session)
            default_role_id = SqlAlchemyRoleRepository(unit.session).find_default_role().role_id
            for account in demo_tenant.get("accounts", []):
                account_type = AccountType(account["account_type"])
                accounts.add_user_account(
                    UserAccount(
                        uuid4(), account["email"], account["display_name"], account_type,
                        InterfaceLanguage(account.get("preferred_language", "ar")), is_active=True,
                        department_id=department_id_by_name_en[account["department"]] if "department" in account else None,
                        role_id=default_role_id if account_type is AccountType.TENANT_EMPLOYEE else None,
                    ),
                    hash_password(account["password"]),
                )
        created.append(entry.tenant_slug)
    return created


def define_demo_complaint_types(session, complaint_types: list[dict], department_id_by_name_en: dict) -> None:
    """D17: each type in its department, at the active priority level with that English name."""
    priority_levels = SqlAlchemyPriorityLevelRepository(session)
    level_id_by_name_en = {level.name_en: level.priority_level_id for level in priority_levels.list_active_priority_levels()}
    editor = ComplaintTypeEditor(
        SqlAlchemyComplaintTypeRepository(session), SqlAlchemyDepartmentRepository(session), priority_levels
    )
    for complaint_type in complaint_types:
        editor.define_complaint_type(
            department_id=department_id_by_name_en[complaint_type["department"]],
            name_ar=complaint_type["name_ar"],
            name_en=complaint_type["name_en"],
            priority_level_id=level_id_by_name_en[complaint_type["priority_level"]],
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=DEFAULT_DEMO_TENANTS_FILE)
    arguments = parser.parse_args()
    settings = ApplicationSettings.from_environment()
    upgrade_directory_database(settings.directory_database_url)
    demo_tenants = yaml.safe_load(arguments.file.read_text(encoding="utf-8"))["tenants"]
    created = seed_demo_tenants(BackgroundProcessRuntime.from_settings(settings), demo_tenants)
    print(f"provisioned: {created or 'nothing new'}")


if __name__ == "__main__":
    main()
