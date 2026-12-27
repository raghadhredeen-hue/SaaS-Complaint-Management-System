"""Complaint types on PostgreSQL (D17, migration 0026; TEST_POSTGRESQL_ADMIN_URL, skipped otherwise).

- Two active types of one department cannot share a name even when two requests race (unique index).

Sprint 2 (platform administration and tenant setup): the tests that submit a complaint with its type (the type kept
on the complaint, a type in use never deleted) return with complaint submission (Sprint 3).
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


def _customer_id(session):
    from sqlalchemy import text

    customer_id = uuid4()
    session.execute(text(
        "INSERT INTO user_accounts (user_account_id, email, password_hash, display_name, account_type, preferred_language) "
        "VALUES (:id, :email, 'x', 'Customer', 'customer', 'ar')"
    ), {"id": customer_id, "email": f"{customer_id.hex[:8]}@example.test"})
    return customer_id
