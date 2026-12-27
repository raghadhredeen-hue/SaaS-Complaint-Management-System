/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { TenantRegistrationRequest } from '../models/TenantRegistrationRequest';
import type { TenantRegistrationResponse } from '../models/TenantRegistrationResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class TenantRegistrationsService {
    /**
     * Register Tenant
     * Registers an organization and its tenant admin; nobody can use it before the super admin approves it.
     * 429 after 2 accepted registrations from one network address in an hour (`registration_limit.py`).
     * @returns TenantRegistrationResponse Successful Response
     * @throws ApiError
     */
    public static registerTenant({
        requestBody,
    }: {
        requestBody: TenantRegistrationRequest,
    }): CancelablePromise<TenantRegistrationResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/tenant-registrations',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
