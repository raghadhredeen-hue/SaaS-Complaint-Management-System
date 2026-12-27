"""The routers of `application_factory.API_ROUTERS`, for HTTP tests without a database.

It mounts the same routers under `/api/v1` and registers the same error
responses as `create_app()`. Tests replace the wiring dependencies with
in-memory implementations, and replace the authenticated account. The
registration limit starts empty for every request unless a test gives its own. The end-to-end
tests in `tests/end_to_end/` use the real `create_app()` instead.
"""

from collections.abc import Callable
from uuid import uuid4

from fastapi import FastAPI

from core_service.application_factory import include_api_routers
from core_service.authentication.account_type import AccountType
from core_service.authentication.authenticated_account import AuthenticatedAccount
from core_service.authentication.authenticated_account_dependency import get_authenticated_account
from core_service.authentication.authentication_dependencies import get_registration_limit
from core_service.authentication.permission_catalog import PermissionCode, permission_codes_for
from core_service.authentication.registration_limit import RegistrationLimit
from core_service.complaint_api.domain_error_http_mapping import register_domain_error_responses
from core_service.tests.in_memory_repositories.in_memory_login_and_registration_records import InMemoryRegistrationRecords


class AuthenticatedAccountHolder:
    """Holds the account the next request is made as."""

    def __init__(self) -> None:
        self.account = account_with(AccountType.TENANT_EMPLOYEE)

    def __call__(self) -> AuthenticatedAccount:
        return self.account


def account_with(
    account_type: AccountType, *permission_codes: PermissionCode, account_id=None, department_id=None
) -> AuthenticatedAccount:
    """Without explicit codes, the account holds what its type holds in production (`permission_codes_for`)."""
    codes = frozenset(permission_codes) if permission_codes else permission_codes_for(account_type)
    return AuthenticatedAccount(account_id or uuid4(), account_type, codes, department_id)


def http_test_application(
    authenticated_account: AuthenticatedAccountHolder, dependency_overrides: dict[Callable, Callable]
) -> FastAPI:
    application = FastAPI()
    include_api_routers(application)
    register_domain_error_responses(application)
    # The registration limit counts in the directory database; a test about it gives its own records.
    application.dependency_overrides = {
        get_authenticated_account: authenticated_account,
        get_registration_limit: lambda: RegistrationLimit(InMemoryRegistrationRecords()),
        **dependency_overrides,
    }
    return application
