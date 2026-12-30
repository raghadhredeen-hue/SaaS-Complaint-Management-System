/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PermissionCode } from './PermissionCode';
export type PermissionDelegationResponse = {
    permission_delegation_id: string;
    delegate_account_id: string;
    permission_code: PermissionCode;
    granted_by_account_id: string;
    granted_at: string;
};

