"""Builds the data a database test needs through the real repositories, so tests depend on no prepared data."""

from uuid import UUID, uuid4

from core_service.authentication.account_type import AccountType
from core_service.authentication.password_hashing import hash_password
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
from core_service.repositories.authentication.user_account_repository import SqlAlchemyUserAccountRepository


def add_test_account(session, account_type: AccountType, display_name: str = "Test account", password: str = "test-password") -> UserAccount:
    """An employee gets the default role «موظف» / "Employee" (both employee permissions), as in migration 0015."""
    from core_service.repositories.authentication.role_repository import SqlAlchemyRoleRepository

    role_id = (
        SqlAlchemyRoleRepository(session).find_default_role().role_id if account_type is AccountType.TENANT_EMPLOYEE else None
    )
    account = UserAccount(
        uuid4(), f"{uuid4().hex[:12]}@example.test", display_name, account_type, InterfaceLanguage.ARABIC, True,
        role_id=role_id,
    )
    SqlAlchemyUserAccountRepository(session).add_user_account(account, hash_password(password))
    return account


def add_test_complaint(session) -> tuple[UUID, UUID]:
    """A `new` complaint with its registration row, submitted by a new customer. Returns (complaint id, customer id)."""
    from core_service.complaint_lifecycle.complaint_lifecycle_dependencies import complaint_status_transition_recorder_for
    from core_service.repositories.complaint_lifecycle.complaint_record_repository import SqlAlchemyComplaintRecordRepository
    from core_service.complaint_lifecycle.complaint_summary import NewComplaint
    from core_service.event_publisher_consumer.domain_event_dispatcher import DomainEventDispatcher, DomainEventSubscriptions

    customer = add_test_account(session, AccountType.CUSTOMER, "Test customer")
    complaints = SqlAlchemyComplaintRecordRepository(session)
    complaint_id = uuid4()
    complaints.add_new_complaint(
        NewComplaint(complaint_id, complaints.allocate_reference_number(), customer.user_account_id, "عنوان", "وصف")
    )
    complaint_status_transition_recorder_for(session, DomainEventDispatcher(DomainEventSubscriptions())).record_registration(
        complaint_id, customer.user_account_id
    )
    return complaint_id, customer.user_account_id
