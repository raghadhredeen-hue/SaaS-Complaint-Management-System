"""A customer creates their own account (FR-38): active at once, logged in, and told by email at the registered address."""

from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.account_type import AccountType
from core_service.authentication.authentication_dependencies import get_customer_registration
from core_service.authentication.authentication_domain_errors import (
    EmailAddressInvalid,
    EmailAlreadyRegistered,
    PhoneNumberInvalid,
)
from core_service.authentication.authentication_domain_events import CustomerRegistered
from core_service.authentication.password_hashing import password_matches
from core_service.authentication.permission_catalog import permission_codes_for
from core_service.authentication.user_accounts.customer_registration import (
    CustomerRegistration,
    CustomerRegistrationForm,
)
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount
from core_service.event_publisher_consumer.domain_event_dispatcher import (
    DomainEventDispatcher,
    DomainEventSubscriptions,
)
from core_service.tenant_resolver.resolved_tenant import ResolvedTenant
from core_service.tenant_resolver.tenant_resolver import resolve_request_tenant
from core_service.tests.http_test_application import AuthenticatedAccountHolder, http_test_application
from core_service.tests.in_memory_repositories.in_memory_user_account_and_delegation_repositories import (
    InMemoryUserAccountRepository,
)

SIGNING_KEY = "test-signing-key-with-at-least-32-characters"
TENANT = ResolvedTenant(uuid4(), "north-telecom", "tenant_north_telecom", "North Telecom")
EXISTING = UserAccount(uuid4(), "Taken@North.test", "موجود", AccountType.CUSTOMER, InterfaceLanguage.ARABIC, True)


class RegistrationBench:
    def __init__(self) -> None:
        self.accounts = InMemoryUserAccountRepository([EXISTING])
        self.access_tokens = AccessTokenIssuance(SIGNING_KEY, timedelta(hours=8))
        self.registered: list[CustomerRegistered] = []
        subscriptions = DomainEventSubscriptions()
        subscriptions.subscribe_in_transaction(CustomerRegistered, self.registered.append)
        self.registration = CustomerRegistration(
            self.accounts, self.accounts, self.access_tokens, DomainEventDispatcher(subscriptions)
        )


def _form(**changes) -> CustomerRegistrationForm:
    values = {"display_name": "  سارة   أحمد ", "email": " sara@north.test ", "password": "sara-password-1",
              "preferred_language": InterfaceLanguage.ENGLISH, "phone_number": ""}
    return CustomerRegistrationForm(**{**values, **changes})


def test_the_new_customer_is_active_logged_in_and_told_by_email() -> None:
    bench = RegistrationBench()

    result = bench.registration.register_customer(_form(), TENANT.tenant_id)

    account = result.user_account
    assert (account.email, account.display_name, account.account_type, account.is_active, account.phone_number) == (
        "sara@north.test", "سارة أحمد", AccountType.CUSTOMER, True, None
    )
    assert account.preferred_language is InterfaceLanguage.ENGLISH
    assert password_matches("sara-password-1", bench.accounts.password_hashes[account.user_account_id])
    claims = bench.access_tokens.verify_access_token(result.access_token)
    assert (claims.account_id, claims.tenant_id, claims.password_version) == (account.user_account_id, TENANT.tenant_id, 1)
    assert bench.registered == [
        CustomerRegistered(account.user_account_id, "sara@north.test", "سارة أحمد", InterfaceLanguage.ENGLISH)
    ]


def test_an_email_already_used_in_the_tenant_is_refused_whatever_its_case() -> None:
    bench = RegistrationBench()

    with pytest.raises(EmailAlreadyRegistered):
        bench.registration.register_customer(_form(email="taken@NORTH.test"), TENANT.tenant_id)

    assert len(bench.accounts.accounts) == 1 and bench.registered == []


def test_the_phone_number_is_optional_and_stored_with_latin_digits() -> None:
    bench = RegistrationBench()

    result = bench.registration.register_customer(_form(phone_number=" +٩٦٣ ٩٤٤-١٢٣٤٥٦ "), TENANT.tenant_id)

    assert result.user_account.phone_number == "+963 944-123456"


@pytest.mark.parametrize(
    ("changes", "error"),
    [({"email": "sara-at-north"}, EmailAddressInvalid), ({"phone_number": "call me"}, PhoneNumberInvalid),
     ({"phone_number": "12-34"}, PhoneNumberInvalid)],
    ids=["email_without_at", "phone_with_letters", "phone_too_short"],
)
def test_an_invalid_email_or_phone_number_creates_nothing(changes, error) -> None:
    bench = RegistrationBench()

    with pytest.raises(error):
        bench.registration.register_customer(_form(**changes), TENANT.tenant_id)

    assert len(bench.accounts.accounts) == 1 and bench.registered == []


@pytest.fixture
def bench() -> RegistrationBench:
    return RegistrationBench()


@pytest.fixture
def client(bench) -> TestClient:
    return TestClient(http_test_application(AuthenticatedAccountHolder(), {
        resolve_request_tenant: lambda: TENANT,
        get_customer_registration: lambda: bench.registration,
    }))


def _body(**changes) -> dict:
    return {"display_name": "سارة", "email": "sara@north.test", "password": "sara-password-1",
            "preferred_language": "ar", **changes}


def test_registration_answers_201_with_a_customer_login(client, bench) -> None:
    response = client.post("/api/v1/customer-registrations", json=_body(phone_number="0944 123 456"))

    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["account_type"], body["email"], body["phone_number"], body["preferred_language"]) == (
        "customer", "sara@north.test", "0944 123 456", "ar"
    )
    assert body["permission_codes"] == sorted(permission_codes_for(AccountType.CUSTOMER))
    assert bench.access_tokens.verify_access_token(body["access_token"]).account_id.hex == body["account_id"].replace("-", "")


@pytest.mark.parametrize(
    ("changes", "status_code", "error_code"),
    [({"email": "TAKEN@north.test"}, 409, "email_already_registered"),
     ({"email": "no-domain@north"}, 422, "email_address_invalid"),
     ({"phone_number": "abc"}, 422, "phone_number_invalid"),
     ({"password": "short"}, 422, "request_invalid"),
     ({"display_name": "   "}, 422, "request_invalid"),
     ({"account_type": "tenant_admin"}, 422, "request_invalid")],
    ids=["email_taken", "email_invalid", "phone_invalid", "password_short", "name_blank", "no_other_account_type"],
)
def test_refusals_carry_the_code_the_page_translates(client, changes, status_code, error_code) -> None:
    response = client.post("/api/v1/customer-registrations", json=_body(**changes))

    assert (response.status_code, response.json()["error_code"]) == (status_code, error_code)
