"""Request and response shapes (DTOs) of employee accounts (FR-06): the list the tenant admin picks from
(FR-17, delegation) and manages, and the forms that create and edit an employee.
"""

from uuid import UUID

from pydantic import BaseModel, ConfigDict

from core_service.authentication.authentication_schemas import DisplayName, TypedEmail
from core_service.authentication.user_accounts.employee_account_management import (
    EmployeeAccountChanges,
    EmployeeAccountForm,
)
from core_service.authentication.user_accounts.user_account import InterfaceLanguage, UserAccount


class EmployeeAccountResponse(BaseModel):
    account_id: UUID
    display_name: str
    email: str
    department_id: UUID | None
    role_id: UUID | None
    preferred_language: InterfaceLanguage
    is_active: bool

    @classmethod
    def from_user_account(cls, account: UserAccount) -> "EmployeeAccountResponse":
        return cls(
            account_id=account.user_account_id,
            display_name=account.display_name,
            email=account.email,
            department_id=account.department_id,
            role_id=account.role_id,
            preferred_language=account.preferred_language,
            is_active=account.is_active,
        )


class EmployeeAccountCreationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName
    email: TypedEmail
    department_id: UUID
    role_id: UUID
    preferred_language: InterfaceLanguage

    def form(self) -> EmployeeAccountForm:
        return EmployeeAccountForm(
            self.display_name, self.email, self.department_id, self.role_id, self.preferred_language
        )


class EmployeeAccountRevisionRequest(BaseModel):
    """Only the fields sent are changed; a field sent as null is ignored. The email cannot be sent: it never changes."""

    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName | None = None
    department_id: UUID | None = None
    role_id: UUID | None = None
    preferred_language: InterfaceLanguage | None = None

    def sent_changes(self) -> EmployeeAccountChanges:
        return EmployeeAccountChanges(**self.model_dump(exclude_unset=True, exclude_none=True))
