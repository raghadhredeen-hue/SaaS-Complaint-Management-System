/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AccountType } from './AccountType';
import type { InterfaceLanguage } from './InterfaceLanguage';
import type { PermissionCode } from './PermissionCode';
/**
 * The permission codes let the frontend show only what the account may use; the server still checks each call.
 */
export type AuthenticatedAccountResponse = {
    account_id: string;
    account_type: AccountType;
    display_name: string;
    email: string;
    phone_number: (string | null);
    preferred_language: InterfaceLanguage;
    department_id: (string | null);
    permission_codes: Array<PermissionCode>;
};

