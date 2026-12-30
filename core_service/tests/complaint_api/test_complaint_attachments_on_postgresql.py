"""FR-30 on PostgreSQL: the table, the audit entries, and the limit when two files arrive at the same moment.

Runs on tenant databases provisioned for the test session (TEST_POSTGRESQL_ADMIN_URL); skipped without it.
"""

import io
import threading
import time

import pytest

pytestmark = pytest.mark.requires_tenant_database


def _management(session, storage):
    from core_service.complaint_api.complaint_attachment_management import ComplaintAttachmentManagement
    from core_service.repositories.complaint_api.complaint_attachment_repository import SqlAlchemyComplaintAttachmentRepository
    from core_service.notifications_and_audit.audit_log_recording import AuditLogRecorder, subscribe_audit_log_recording
    from core_service.repositories.notifications_and_audit.audit_log_repository import SqlAlchemyAuditLogRepository
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher, DomainEventSubscriptions
    from core_service.authentication.complaint_visibility_scope import ComplaintVisibilityCheck

    subscriptions = DomainEventSubscriptions()
    subscribe_audit_log_recording(subscriptions, AuditLogRecorder(SqlAlchemyAuditLogRepository(session)))
    attachments = SqlAlchemyComplaintAttachmentRepository(session)
    return ComplaintAttachmentManagement(
        ComplaintVisibilityCheck(SqlAlchemyComplaintRecordRepository(session)), attachments, attachments, storage,
        DomainEventDispatcher(subscriptions),
    )


def _customer(customer_id):
    from core_service.authentication.account_type import AccountType
    from core_service.tests.http_test_application import account_with

    return account_with(AccountType.CUSTOMER, account_id=customer_id)


def test_an_attachment_is_stored_listed_audited_and_removed(tenant_database_session, tmp_path) -> None:
    from uuid import uuid4

    from sqlalchemy import text

    from core_service.tenant_file_storage.local_volume_tenant_file_storage import LocalVolumeTenantFileStorage
    from core_service.tests.complaint_api.attachment_file_samples import XLSX_CONTENT
    from core_service.tests.database_fixtures.tenant_test_data import add_test_complaint

    complaint_id, customer_id = add_test_complaint(tenant_database_session)
    customer = _customer(customer_id)
    management = _management(tenant_database_session, LocalVolumeTenantFileStorage(tmp_path, uuid4()))

    attachment = management.add_attachment(customer, complaint_id, "كشف حساب.xlsx", io.BytesIO(XLSX_CONTENT))

    assert management.list_attachments(customer, complaint_id) == [attachment]
    stored = tenant_database_session.execute(
        text("SELECT file_name, file_type, size_in_bytes, uploaded_by_customer FROM complaint_attachments "
             "WHERE complaint_attachment_id = :id"),
        {"id": attachment.complaint_attachment_id},
    ).one()
    assert tuple(stored) == ("كشف حساب.xlsx", "xlsx", len(XLSX_CONTENT), True)

    management.remove_attachment(customer, complaint_id, attachment.complaint_attachment_id)
    assert management.list_attachments(customer, complaint_id) == []
    actions = tenant_database_session.execute(
        text("SELECT audit_log_action FROM audit_log_entries WHERE complaint_id = :id ORDER BY performed_at"),
        {"id": complaint_id},
    ).scalars().all()
    assert actions == ["complaint_attachment_added", "complaint_attachment_removed"]


def test_two_files_sent_at_once_for_the_last_place_accept_one(postgresql_test_cluster, tmp_path) -> None:
    from uuid import uuid4

    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from core_service.complaint_api.complaint_attachment import MAXIMUM_COMPLAINT_ATTACHMENTS
    from core_service.complaint_api.complaint_api_domain_errors import ComplaintAttachmentLimitReached
    from core_service.tenant_file_storage.local_volume_tenant_file_storage import LocalVolumeTenantFileStorage
    from core_service.tests.complaint_api.attachment_file_samples import PDF_CONTENT
    from core_service.tests.database_fixtures.isolated_tenant_databases import provision_test_tenants
    from core_service.tests.database_fixtures.tenant_test_data import add_test_complaint

    tenant = provision_test_tenants(postgresql_test_cluster, 1)[0]
    engine = create_engine(postgresql_test_cluster.database_url(tenant.database_name))
    storage = LocalVolumeTenantFileStorage(tmp_path, uuid4())
    with Session(engine) as session, session.begin():
        complaint_id, customer_id = add_test_complaint(session)
        for index in range(MAXIMUM_COMPLAINT_ATTACHMENTS - 1):
            _management(session, storage).add_attachment(
                _customer(customer_id), complaint_id, f"{index}.pdf", io.BytesIO(PDF_CONTENT)
            )

    first_holds_the_lock = threading.Event()
    outcomes: list[str] = []

    def attach(hold_the_lock: bool) -> None:
        with Session(engine) as session, session.begin():
            try:
                _management(session, storage).add_attachment(
                    _customer(customer_id), complaint_id, "last.pdf", io.BytesIO(PDF_CONTENT)
                )
            except ComplaintAttachmentLimitReached as refused:
                outcomes.append(refused.__class__.__name__)
                return
            if hold_the_lock:
                first_holds_the_lock.set()
                time.sleep(0.5)  # the second request is waiting for the complaint's lock meanwhile
            outcomes.append("accepted")

    first = threading.Thread(target=attach, args=(True,))
    first.start()
    first_holds_the_lock.wait(timeout=10)
    second = threading.Thread(target=attach, args=(False,))
    second.start()
    first.join()
    second.join()
    with Session(engine) as session:
        from sqlalchemy import text

        count = session.execute(
            text("SELECT count(*) FROM complaint_attachments WHERE complaint_id = :id"), {"id": complaint_id}
        ).scalar_one()
    engine.dispose()
    assert sorted(outcomes) == ["ComplaintAttachmentLimitReached", "accepted"]
    assert count == MAXIMUM_COMPLAINT_ATTACHMENTS
