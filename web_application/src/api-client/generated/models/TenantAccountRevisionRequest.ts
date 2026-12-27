/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { TenantAccessStatus } from './TenantAccessStatus';
/**
 * Only the fields sent are changed; a field sent as null is ignored. The address never changes.
 */
export type TenantAccountRevisionRequest = {
    display_name?: (string | null);
    access_status?: (TenantAccessStatus | null);
    subscription_plan_id?: (string | null);
};

