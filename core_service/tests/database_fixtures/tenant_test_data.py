"""Builds the data a database test needs through the real repositories, so tests depend on no prepared data."""

from uuid import uuid4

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
