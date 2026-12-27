/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PublicTenantBrandingResponse } from '../models/PublicTenantBrandingResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class TenantBrandingService {
    /**
     * Get Public Tenant Branding
     * No login: the login page of the tenant's address shows it. An unknown address answers 404 (`tenant_not_found`).
     * @returns PublicTenantBrandingResponse Successful Response
     * @throws ApiError
     */
    public static getPublicTenantBranding(): CancelablePromise<PublicTenantBrandingResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/public/tenant-branding',
        });
    }
    /**
     * Get Public Tenant Logo
     * No login (the login page and the emails show it). Only the current logo; its address changes with each upload,
     * so it may be cached for good.
     * @returns any The logo.
     * @throws ApiError
     */
    public static getPublicTenantLogo({
        logoId,
        tenantSlug,
    }: {
        logoId: string,
        tenantSlug: string,
    }): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/public/tenants/{tenant_slug}/logos/{logo_id}',
            path: {
                'logo_id': logoId,
                'tenant_slug': tenantSlug,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
