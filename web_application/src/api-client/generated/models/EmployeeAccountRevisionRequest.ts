/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InterfaceLanguage } from './InterfaceLanguage';
/**
 * Only the fields sent are changed; a field sent as null is ignored. The email cannot be sent: it never changes.
 */
export type EmployeeAccountRevisionRequest = {
    display_name?: (string | null);
    department_id?: (string | null);
    role_id?: (string | null);
    preferred_language?: (InterfaceLanguage | null);
};

