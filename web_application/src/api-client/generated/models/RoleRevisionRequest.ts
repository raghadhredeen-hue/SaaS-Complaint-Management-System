/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PermissionCode } from './PermissionCode';
/**
 * Only the fields sent are changed; a field sent as null is ignored.
 */
export type RoleRevisionRequest = {
    name_ar?: (string | null);
    name_en?: (string | null);
    permission_codes?: (Array<PermissionCode> | null);
};

