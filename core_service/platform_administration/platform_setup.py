"""`PlatformSetup`: the platform owner creates the first super admin account, once (FR-01).

The setup page works while the platform has no super admin. Creating the first one locks the
table, so two setups at the same moment cannot both succeed; every later attempt is refused
(`PlatformAlreadySetUp`). The new super admin is logged in at once, and the setup is the first
entry of the platform log, made by them (step 7b).
"""

from collections.abc import Callable
from uuid import UUID, uuid4

from core_service.authentication.access_token_issuance import AccessTokenIssuance
from core_service.authentication.authentication_domain_errors import EmailAddressInvalid
from core_service.authentication.password_hashing import hash_password
from core_service.authentication.super_admin_account import SuperAdminAccount
from core_service.authentication.super_admin_login import PlatformLoginResult
from core_service.authentication.user_accounts.user_account import is_plausible_email
from core_service.platform_administration.platform_administration_domain_errors import PlatformAlreadySetUp
from core_service.platform_administration.platform_audit_log import PlatformAuditLogRecorder
from core_service.platform_administration.platform_audit_log_entry import PlatformAction
from core_service.repositories.directory_db.super_admin_account_repository import (
    PlatformSetupState,
    PlatformSetupWriter,
)


class PlatformSetup:
    def __init__(
        self,
        setup_state: PlatformSetupState,
        setup_writer: PlatformSetupWriter,
        access_token_issuance: AccessTokenIssuance,
        platform_audit_log_recorder: PlatformAuditLogRecorder,
        new_account_id: Callable[[], UUID] = uuid4,
    ) -> None:
        self._platform_audit_log_recorder = platform_audit_log_recorder
        self._setup_state = setup_state
        self._setup_writer = setup_writer
        self._access_token_issuance = access_token_issuance
        self._new_account_id = new_account_id

    def is_open(self) -> bool:
        return self._setup_state.count_super_admin_accounts() == 0

    def set_up_platform(self, display_name: str, email: str, password: str) -> PlatformLoginResult:
        email = email.strip()
        if not is_plausible_email(email):
            raise EmailAddressInvalid()
        if self._setup_writer.lock_super_admin_accounts_for_setup() > 0:
            raise PlatformAlreadySetUp()
        account = SuperAdminAccount(self._new_account_id(), email, " ".join(display_name.split()))
        self._setup_writer.add_super_admin_account(account, hash_password(password))
        self._platform_audit_log_recorder.record(PlatformAction.PLATFORM_SET_UP, account.super_admin_account_id)
        return PlatformLoginResult(
            self._access_token_issuance.issue_platform_access_token(account.super_admin_account_id, account.password_version),
            account,
        )
