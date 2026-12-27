/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { TenantAccessStatus } from './TenantAccessStatus';
import type { TenantRegistrationSource } from './TenantRegistrationSource';
export type TenantAccountResponse = {
    tenant_id: string;
    tenant_slug: string;
    display_name: string;
    access_status: TenantAccessStatus;
    registration_source: TenantRegistrationSource;
    registered_at: (string | null);
    subscription_plan_id: (string | null);
};

