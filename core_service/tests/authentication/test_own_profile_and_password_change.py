"""The own profile (FR-26) and changing a known password (FR-27), for every account type."""

from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.access_token_issuance import AccessTokenClaims, AccessTokenIssuance
from core_service.authentication.account_permission_codes import AccountPermissionCodes
from core_service.authentication.account_type import AccountType
from core_service.authentication.authenticated_account_dependency import get_authenticated_account
from core_service.authentication.authentication_dependencies import (
    get_own_profile_editor,
    get_password_change,
)
from core_service.authentication.authentication_domain_errors import (
    AuthenticationRequired,
    CurrentPasswordIncorrect,
    PhoneNumberInvalid,
)
from core_service.authentication.password_change import PasswordChange
from core_service.authentication.password_hashing import hash_password, password_matches
from core_service.authentication.user_accounts.own_profile_editing import OwnProfileChanges, OwnProfileEditor
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tests.http_test_application import AuthenticatedAccountHolder, account_with, http_test_application
from core_service.tests.in_memory_repositories.in_memory_role_repository import InMemoryRoleRepository
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryPermissionDelegationRepository,
    InMemoryUserAccountRepository,
)


def _permission_codes() -> AccountPermissionCodes:
    return AccountPermissionCodes(InMemoryPermissionDelegationRepository(), InMemoryRoleRepository())


SIGNING_KEY = "test-signing-key-with-at-least-32-characters"
TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")
ACCOUNT_ID = uuid4()


def _account(account_type: AccountType = AccountType.TENANT_EMPLOYEE) -> UserAccount:
    return UserAccount(ACCOUNT_ID, "omar@north.test", "عمر", account_type, InterfaceLanguage.ARABIC, True,
                       phone_number="0944 000 111")


class ProfileBench:
    def __init__(self, account_type: AccountType = AccountType.TENANT_EMPLOYEE) -> None:
        self.accounts = InMemoryUserAccountRepository([_account(account_type)], {ACCOUNT_ID: hash_password("old-password")})
        self.access_tokens = AccessTokenIssuance(SIGNING_KEY, timedelta(hours=8))
        self.editor = OwnProfileEditor(self.accounts, self.accounts)
        self.password_change = PasswordChange(self.accounts, self.accounts, self.access_tokens)


def test_only_the_fields_given_change() -> None:
    bench = ProfileBench()

    account = bench.editor.revise_own_profile(ACCOUNT_ID, OwnProfileChanges(preferred_language=InterfaceLanguage.ENGLISH))

    assert (account.display_name, account.phone_number, account.preferred_language, account.email) == (
        "عمر", "0944 000 111", InterfaceLanguage.ENGLISH, "omar@north.test"
    )


def test_the_name_and_phone_are_cleaned_and_an_empty_phone_clears_it() -> None:
    bench = ProfileBench()

    renamed = bench.editor.revise_own_profile(ACCOUNT_ID, OwnProfileChanges(display_name="  عمر   خالد ", phone_number="٠٩٥٥ ٢٢٢ ٣٣٣"))
    cleared = bench.editor.revise_own_profile(ACCOUNT_ID, OwnProfileChanges(phone_number="  "))

    assert (renamed.display_name, renamed.phone_number) == ("عمر خالد", "0955 222 333")
    assert cleared.phone_number is None


def test_an_invalid_phone_number_changes_nothing() -> None:
    bench = ProfileBench()

    with pytest.raises(PhoneNumberInvalid):
        bench.editor.revise_own_profile(ACCOUNT_ID, OwnProfileChanges(display_name="اسم آخر", phone_number="x1"))

    assert bench.accounts.accounts[ACCOUNT_ID].display_name == "عمر"


def test_a_wrong_current_password_changes_nothing() -> None:
    bench = ProfileBench()

    with pytest.raises(CurrentPasswordIncorrect):
        bench.password_change.change_password(ACCOUNT_ID, "not-it", "new-password-1", TENANT.tenant_id)

    assert password_matches("old-password", bench.accounts.password_hashes[ACCOUNT_ID])
    assert bench.accounts.accounts[ACCOUNT_ID].password_version == 1


def test_the_other_devices_are_logged_out_and_this_one_gets_a_new_token() -> None:
    bench = ProfileBench()
    other_device = AccessTokenClaims(ACCOUNT_ID, TENANT.tenant_id, password_version=1)

    new_token = bench.password_change.change_password(ACCOUNT_ID, "old-password", "new-password-1", TENANT.tenant_id)

    assert password_matches("new-password-1", bench.accounts.password_hashes[ACCOUNT_ID])
    with pytest.raises(AuthenticationRequired):
        get_authenticated_account(other_device, bench.accounts, _permission_codes())
    this_device = bench.access_tokens.verify_access_token(new_token)
    assert this_device.password_version == 2
    assert get_authenticated_account(this_device, bench.accounts, _permission_codes()).account_id == ACCOUNT_ID


@pytest.fixture
def bench() -> ProfileBench:
    return ProfileBench(AccountType.CUSTOMER)


@pytest.fixture
def client(bench) -> TestClient:
    holder = AuthenticatedAccountHolder()
    holder.account = account_with(AccountType.CUSTOMER, account_id=ACCOUNT_ID)
    return TestClient(http_test_application(holder, {
        resolve_request_tenant: lambda: TENANT,
        get_own_profile_editor: lambda: bench.editor,
        get_password_change: lambda: bench.password_change,
    }))


def test_patch_me_answers_the_whole_account_with_email_and_phone(client) -> None:
    response = client.patch("/api/v1/me", json={"display_name": "عمر خالد", "phone_number": ""})

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["display_name"], body["email"], body["phone_number"], body["account_type"]) == (
        "عمر خالد", "omar@north.test", None, "customer"
    )


def test_the_email_cannot_be_changed_from_the_profile(client) -> None:
    response = client.patch("/api/v1/me", json={"email": "other@north.test"})

    assert (response.status_code, response.json()["error_code"]) == (422, "request_invalid")


def test_put_password_answers_the_new_token_or_the_reason(client, bench) -> None:
    wrong = client.put("/api/v1/me/password", json={"current_password": "not-it", "new_password": "new-password-1"})
    short = client.put("/api/v1/me/password", json={"current_password": "old-password", "new_password": "short"})
    changed = client.put("/api/v1/me/password", json={"current_password": "old-password", "new_password": "new-password-1"})

    assert (wrong.status_code, wrong.json()["error_code"]) == (422, "current_password_incorrect")
    assert (short.status_code, short.json()["error_code"]) == (422, "request_invalid")
    assert changed.status_code == 200, changed.text
    assert bench.access_tokens.verify_access_token(changed.json()["access_token"]).password_version == 2
