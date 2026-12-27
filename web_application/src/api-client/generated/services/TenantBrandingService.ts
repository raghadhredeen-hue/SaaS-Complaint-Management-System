/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { Body_replace_tenant_logo } from '../models/Body_replace_tenant_logo';
import type { PublicTenantBrandingResponse } from '../models/PublicTenantBrandingResponse';
import type { TenantBrandColorRequest } from '../models/TenantBrandColorRequest';
import type { TenantBrandingResponse } from '../models/TenantBrandingResponse';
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
    /**
     * Set Tenant Brand Color
     * `brand_color` None goes back to the platform's colour.
     * @returns TenantBrandingResponse Successful Response
     * @throws ApiError
     */
    public static setTenantBrandColor({
        requestBody,
    }: {
        requestBody: TenantBrandColorRequest,
    }): CancelablePromise<TenantBrandingResponse> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/v1/tenant/branding',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Replace Tenant Logo
     * A PNG, JPEG or WebP image of at most 1 MB; it replaces the current logo.
     * @returns TenantBrandingResponse Successful Response
     * @throws ApiError
     */
    public static replaceTenantLogo({
        formData,
    }: {
        formData: Body_replace_tenant_logo,
    }): CancelablePromise<TenantBrandingResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/tenant/branding/logo',
            formData: formData,
            mediaType: 'multipart/form-data',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Remove Tenant Logo
     * Back to the platform's icon.
     * @returns TenantBrandingResponse Successful Response
     * @throws ApiError
     */
    public static removeTenantLogo(): CancelablePromise<TenantBrandingResponse> {
        return __request(OpenAPI, {
            method: 'DELETE',
            url: '/api/v1/tenant/branding/logo',
        });
    }
}
