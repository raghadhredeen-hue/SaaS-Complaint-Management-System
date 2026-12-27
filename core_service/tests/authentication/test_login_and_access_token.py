"""Login (FR-25): one answer for every refusal; the token names the account, the tenant and the password version, nothing more."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_domain_errors import AuthenticationRequired, LoginRefused
from core_service.authentication.login_attempt_limit import NoLoginAttemptLimit
from core_service.authentication.password_hashing import hash_password, password_matches
from core_service.authentication.user_account_login import UserAccountLogin
from core_service.authentication.user_accounts.user_account import (
    InterfaceLanguage,
    UserAccount,
    UserAccountCredentials,
)

SIGNING_KEY = "test-signing-key-with-at-least-32-characters"
TENANT_ID = uuid4()


class CredentialsByEmail:
    def __init__(self, *entries: tuple[UserAccount, str]) -> None:
        self.by_email = {account.email.lower(): UserAccountCredentials(account, hash_password(password)) for account, password in entries}

    def find_credentials_by_email(self, email: str):
        return self.by_email.get(email.strip().lower())


def _account(is_active: bool = True) -> UserAccount:
    return UserAccount(uuid4(), "admin@north.test", "Admin", AccountType.TENANT_ADMIN, InterfaceLanguage.ARABIC, is_active)


def _issuance(now=lambda: datetime.now(UTC)) -> AccessTokenIssuance:
    return AccessTokenIssuance(SIGNING_KEY, timedelta(hours=8), now)


def test_a_correct_password_gives_a_token_naming_the_account_and_its_tenant() -> None:
    account = _account()
    issuance = _issuance()

    login_result = UserAccountLogin(CredentialsByEmail((account, "right-password")), issuance, NoLoginAttemptLimit()).log_in(
        " ADMIN@north.test ", "right-password", TENANT_ID
    )

    claims = issuance.verify_access_token(login_result.access_token)
    assert (claims.account_id, claims.tenant_id, claims.password_version) == (account.user_account_id, TENANT_ID, 1)


@pytest.mark.parametrize(
    ("email", "password", "is_active"),
    [("admin@north.test", "wrong", True), ("nobody@north.test", "right-password", True), ("admin@north.test", "right-password", False)],
    ids=["wrong_password", "unknown_email", "inactive_account"],
)
def test_every_refusal_is_the_same_answer(email, password, is_active) -> None:
    login = UserAccountLogin(CredentialsByEmail((_account(is_active), "right-password")), _issuance(), NoLoginAttemptLimit())

    with pytest.raises(LoginRefused):
        login.log_in(email, password, TENANT_ID)


def test_an_expired_or_forged_token_is_refused() -> None:
    issued_long_ago = _issuance(lambda: datetime.now(UTC) - timedelta(days=2)).issue_access_token(uuid4(), TENANT_ID, 1)
    forged = AccessTokenIssuance("another-signing-key-with-32-characters!!", timedelta(hours=8)).issue_access_token(
        uuid4(), TENANT_ID, 1
    )

    for token in (issued_long_ago, forged, "not-a-token"):
        with pytest.raises(AuthenticationRequired):
            _issuance().verify_access_token(token)


def test_a_short_signing_key_is_refused_at_start_up() -> None:
    with pytest.raises(ValueError):
        AccessTokenIssuance("too-short", timedelta(hours=1))


def test_passwords_are_stored_salted_and_checked() -> None:
    first, second = hash_password("same"), hash_password("same")

    assert first != second and first.startswith("scrypt$")
    assert password_matches("same", first) and not password_matches("other", first)
    assert not password_matches("same", "not-a-hash")
