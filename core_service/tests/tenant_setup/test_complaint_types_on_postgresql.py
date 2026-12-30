"""Complaint types on PostgreSQL (D17, migration 0026; TEST_POSTGRESQL_ADMIN_URL, skipped otherwise).

- The editor, the selection and the submission work on the real tables.
- The complaint keeps the type the customer chose.
- Two active types of one department cannot share a name even when two requests race (unique index).
- A type is never deleted while a complaint points to it.
"""

from uuid import uuid4

import pytest

pytestmark = pytest.mark.requires_tenant_database


def _repositories(session):
    from core_service.repositories.tenant_setup.complaint_type_repository import SqlAlchemyComplaintTypeRepository
    from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository
    from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository

    return (SqlAlchemyComplaintTypeRepository(session), SqlAlchemyDepartmentRepository(session),
            SqlAlchemyPriorityLevelRepository(session))


def _cards_department(session):
    from core_service.tenant_setup.department import Department
    from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository

    cards = Department(uuid4(), "البطاقات", "Cards", "", True)
    SqlAlchemyDepartmentRepository(session).save_department(cards)
    return cards


def test_a_defined_type_is_selectable_and_a_submitted_complaint_keeps_it(tenant_database_session) -> None:
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.complaint_lifecycle.complaint_summary import NewComplaint
    from core_service.tenant_setup.complaint_type_editing import ComplaintTypeEditor
    from core_service.tenant_setup.complaint_type_selection import ComplaintTypeSelection

    session = tenant_database_session
    types, departments, levels = _repositories(session)
    cards = _cards_department(session)
    high = levels.list_active_priority_levels()[0]
    declined = ComplaintTypeEditor(types, departments, levels).define_complaint_type(
        department_id=cards.department_id, name_ar="رفض البطاقة", name_en="Card declined", priority_level_id=high.priority_level_id)

    chosen = ComplaintTypeSelection(types, departments).selectable_complaint_type(declined.complaint_type_id)
    complaints = SqlAlchemyComplaintRecordRepository(session)
    new_complaint = NewComplaint(uuid4(), complaints.allocate_reference_number(), _customer_id(session), "عنوان", "وصف",
                                 chosen.complaint_type_id)
    complaints.add_new_complaint(new_complaint)

    assert complaints.find_complaint_summary(new_complaint.complaint_id).complaint_type_id == declined.complaint_type_id
    assert ComplaintTypeSelection(types, departments).list_selectable_complaint_types() == [declined]


def test_two_active_types_of_one_department_cannot_share_a_name_even_in_a_race(tenant_database_session) -> None:
    from sqlalchemy.exc import IntegrityError

    from core_service.tenant_setup.complaint_type import ComplaintType

    session = tenant_database_session
    types, _, levels = _repositories(session)
    cards = _cards_department(session)
    level_id = levels.list_active_priority_levels()[0].priority_level_id
    types.save_complaint_type(ComplaintType(uuid4(), cards.department_id, "رفض البطاقة", "Card declined", level_id, True))

    savepoint = session.begin_nested()
    with pytest.raises(IntegrityError):  # the editor's lock was skipped on purpose: only the index stands
        types.save_complaint_type(ComplaintType(uuid4(), cards.department_id, "أخرى", "CARD DECLINED", level_id, True))
    savepoint.rollback()


def test_a_type_in_use_cannot_be_deleted(tenant_database_session) -> None:
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.complaint_lifecycle.complaint_summary import NewComplaint
    from core_service.tenant_setup.complaint_type import ComplaintType

    session = tenant_database_session
    types, _, levels = _repositories(session)
    cards = _cards_department(session)
    used = ComplaintType(uuid4(), cards.department_id, "نوع", "Type", levels.list_active_priority_levels()[0].priority_level_id, True)
    types.save_complaint_type(used)
    complaints = SqlAlchemyComplaintRecordRepository(session)
    complaints.add_new_complaint(NewComplaint(uuid4(), complaints.allocate_reference_number(), _customer_id(session),
                                              "عنوان", "وصف", used.complaint_type_id))

    savepoint = session.begin_nested()
    with pytest.raises(IntegrityError):
        session.execute(text("DELETE FROM complaint_types WHERE complaint_type_id = :id"), {"id": used.complaint_type_id})
        session.flush()
    savepoint.rollback()


def _customer_id(session):
    from sqlalchemy import text

    customer_id = uuid4()
    session.execute(text(
        "INSERT INTO user_accounts (user_account_id, email, password_hash, display_name, account_type, preferred_language) "
        "VALUES (:id, :email, 'x', 'Customer', 'customer', 'ar')"
    ), {"id": customer_id, "email": f"{customer_id.hex[:8]}@example.test"})
    return customer_id
