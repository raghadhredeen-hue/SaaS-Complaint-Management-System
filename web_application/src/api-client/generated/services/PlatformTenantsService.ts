/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { TenantAccountResponse } from '../models/TenantAccountResponse';
import type { TenantAccountRevisionRequest } from '../models/TenantAccountRevisionRequest';
import type { TenantCreationRequest } from '../models/TenantCreationRequest';
import type { TenantRegistrationRejectionRequest } from '../models/TenantRegistrationRejectionRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class PlatformTenantsService {
    /**
     * List Tenant Accounts
     * @returns TenantAccountResponse Successful Response
     * @throws ApiError
     */
    public static listTenantAccounts(): CancelablePromise<Array<TenantAccountResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/platform/tenants',
        });
    }
    /**
     * Create Tenant Account
     * Creates an active tenant with its database; its tenant admin is emailed a link to set their password.
     * @returns TenantAccountResponse Successful Response
     * @throws ApiError
     */
    public static createTenantAccount({
        requestBody,
    }: {
        requestBody: TenantCreationRequest,
    }): CancelablePromise<TenantAccountResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/platform/tenants',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Revise Tenant Account
     * The registered name, and the access status: approve, suspend or reactivate (409 for any other change).
     * @returns TenantAccountResponse Successful Response
     * @throws ApiError
     */
    public static reviseTenantAccount({
        tenantId,
        requestBody,
    }: {
        tenantId: string,
        requestBody: TenantAccountRevisionRequest,
    }): CancelablePromise<TenantAccountResponse> {
        return __request(OpenAPI, {
            method: 'PATCH',
            url: '/api/v1/platform/tenants/{tenant_id}',
            path: {
                'tenant_id': tenantId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Reject Tenant Registration
     * @returns void
     * @throws ApiError
     */
    public static rejectTenantRegistration({
        tenantId,
        requestBody,
    }: {
        tenantId: string,
        requestBody: TenantRegistrationRejectionRequest,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/platform/tenants/{tenant_id}/registration-rejection',
            path: {
                'tenant_id': tenantId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
