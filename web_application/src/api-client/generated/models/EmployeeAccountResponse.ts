/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InterfaceLanguage } from './InterfaceLanguage';
export type EmployeeAccountResponse = {
    account_id: string;
    display_name: string;
    email: string;
    department_id: (string | null);
    role_id: (string | null);
    preferred_language: InterfaceLanguage;
    is_active: boolean;
};

