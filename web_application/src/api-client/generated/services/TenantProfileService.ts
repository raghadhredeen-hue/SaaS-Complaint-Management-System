/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { TenantProfileResponse } from '../models/TenantProfileResponse';
import type { TenantProfileRevisionRequest } from '../models/TenantProfileRevisionRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class TenantProfileService {
    /**
     * Get Tenant Profile
     * Every account of the tenant reads it: the interface shows the organization's name.
     * @returns TenantProfileResponse Successful Response
     * @throws ApiError
     */
    public static getTenantProfile(): CancelablePromise<TenantProfileResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/tenant/profile',
        });
    }
    /**
     * Revise Tenant Profile
     * @returns TenantProfileResponse Successful Response
     * @throws ApiError
     */
    public static reviseTenantProfile({
        requestBody,
    }: {
        requestBody: TenantProfileRevisionRequest,
    }): CancelablePromise<TenantProfileResponse> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/v1/tenant/profile',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
