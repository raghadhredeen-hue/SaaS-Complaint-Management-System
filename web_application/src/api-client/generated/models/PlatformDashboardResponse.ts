/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ActiveTenantComplaintCountResponse } from './ActiveTenantComplaintCountResponse';
/**
 * FR-03. `complaint_count` is the active tenants' complaints since they began: the sum of `active_tenants`.
 */
export type PlatformDashboardResponse = {
    registered_tenant_count: number;
    active_tenant_count: number;
    complaint_count: number;
    active_tenants: Array<ActiveTenantComplaintCountResponse>;
};

