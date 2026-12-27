"""The migrations and the `*_tables.py` mappings describe the same tables (TEST_POSTGRESQL_ADMIN_URL).

The migrations keep the literal values of the time they were written (lengths,
enum labels), while the mappings read the code's single definitions
(`complaint_field_limits.py`, `MAXIMUM_PRIORITY_LEVEL_NAME_LENGTH`, the enums...).
This test fails as soon as the two differ: a missing or extra table or column,
another type or length, or another nullability. Indexes and constraints that
exist only in the migrations (functional unique indexes, triggers) are not
compared; their behaviour has its own tests.
"""

import pytest

pytestmark = pytest.mark.requires_tenant_database

COMPARED_DIFFERENCES = {"add_table", "remove_table", "add_column", "remove_column", "modify_type", "modify_nullable"}


def _flatten(differences):
    for difference in differences:
        if isinstance(difference, list):
            yield from _flatten(difference)
        else:
            yield difference


def _schema_differences(database_url: str, metadata) -> list[tuple]:
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext
    from sqlalchemy import create_engine

    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection, opts={"compare_type": True})
            differences = compare_metadata(context, metadata)
    finally:
        engine.dispose()
    found = []
    for difference in _flatten(differences):
        kind = difference[0]
        if kind not in COMPARED_DIFFERENCES:
            continue
        if kind == "remove_table" and difference[1].name == "alembic_version":
            continue
        found.append(difference)
    return found


def test_every_tenant_table_matches_its_mapping(provisioned_tenant_database_urls) -> None:
    import core_service.repositories  # noqa: F401  (imports every *_tables.py: see its docstring)
    from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable

    assert _schema_differences(provisioned_tenant_database_urls[0], TenantDatabaseTable.metadata) == []


def test_the_directory_table_matches_its_mapping(postgresql_test_cluster) -> None:
    from core_service.repositories.directory_db.directory_database_tables import DirectoryDatabaseTable

    assert _schema_differences(postgresql_test_cluster.directory_database_url, DirectoryDatabaseTable.metadata) == []


def test_every_enum_type_has_the_labels_of_its_enum(provisioned_tenant_database_urls) -> None:
    """Alembic does not compare enum labels, so the migrations' literal labels are checked here."""
    from sqlalchemy import create_engine, text

    from core_service.notifications_and_audit.audit_log_entry import AuditLogAction
    from core_service.complaint_api.complaint_attachment_file_types import ComplaintAttachmentFileType
    from core_service.complaint_lifecycle.complaint_enums import (
        ComplaintStatus,
        DepartmentRoutingState,
        PriorityAssignmentState,
    )
    from core_service.authentication.account_type import AccountType
    from core_service.authentication.user_accounts.user_account import InterfaceLanguage
    from core_service.notifications_and_audit.email_notification_delivery import EmailNotificationDeliveryStatus

    expected = {
        "complaint_status": [member.value for member in ComplaintStatus],
        "department_routing_state": [member.value for member in DepartmentRoutingState],
        "priority_assignment_state": [member.value for member in PriorityAssignmentState],
        "account_type": [member.value for member in AccountType],
        "interface_language": [member.value for member in InterfaceLanguage],
        "audit_log_action": [member.value for member in AuditLogAction],
        "email_notification_delivery_status": [member.value for member in EmailNotificationDeliveryStatus],
        "complaint_attachment_file_type": [member.value for member in ComplaintAttachmentFileType],
        # No `complaint_form_version_status`: the form versions are in the Document Database (migration 0024).
    }
    engine = create_engine(provisioned_tenant_database_urls[0])
    try:
        with engine.connect() as connection:
            rows = connection.execute(text(
                "SELECT t.typname, e.enumlabel FROM pg_type t JOIN pg_enum e ON e.enumtypid = t.oid ORDER BY t.typname, e.enumsortorder"
            )).all()
    finally:
        engine.dispose()
    found: dict[str, list[str]] = {}
    for type_name, label in rows:
        found.setdefault(type_name, []).append(label)
    assert found == expected


def test_the_transition_reason_limit_of_the_database_is_the_code_s(provisioned_tenant_database_urls) -> None:
    from sqlalchemy import create_engine, text

    from core_service.complaint_lifecycle.complaint_status_transition import MAXIMUM_TRANSITION_REASON_LENGTH

    engine = create_engine(provisioned_tenant_database_urls[0])
    try:
        with engine.connect() as connection:
            definition = connection.execute(text(
                "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'complaint_status_transitions_reason_length'"
            )).scalar_one()
    finally:
        engine.dispose()
    assert f"<= {MAXIMUM_TRANSITION_REASON_LENGTH}" in definition
