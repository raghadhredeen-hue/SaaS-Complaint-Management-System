/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PermissionCode } from './PermissionCode';
export type RoleResponse = {
    role_id: string;
    name_ar: string;
    name_en: string;
    permission_codes: Array<PermissionCode>;
    is_default: boolean;
    employee_count: number;
};

