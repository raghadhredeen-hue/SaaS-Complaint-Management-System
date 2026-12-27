/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AccountType } from './AccountType';
import type { InterfaceLanguage } from './InterfaceLanguage';
import type { PermissionCode } from './PermissionCode';
export type LoginResponse = {
    account_id: string;
    account_type: AccountType;
    display_name: string;
    email: string;
    phone_number: (string | null);
    preferred_language: InterfaceLanguage;
    department_id: (string | null);
    permission_codes: Array<PermissionCode>;
    access_token: string;
};

