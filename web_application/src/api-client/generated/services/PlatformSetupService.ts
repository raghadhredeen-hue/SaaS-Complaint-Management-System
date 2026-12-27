/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PlatformLoginResponse } from '../models/PlatformLoginResponse';
import type { PlatformSetupRequest } from '../models/PlatformSetupRequest';
import type { PlatformSetupStatusResponse } from '../models/PlatformSetupStatusResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class PlatformSetupService {
    /**
     * Get Platform Setup Status
     * @returns PlatformSetupStatusResponse Successful Response
     * @throws ApiError
     */
    public static getPlatformSetupStatus(): CancelablePromise<PlatformSetupStatusResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/platform/setup',
        });
    }
    /**
     * Set Up Platform
     * Creates the first super admin and logs them in (409 once the platform has one).
     * @returns PlatformLoginResponse Successful Response
     * @throws ApiError
     */
    public static setUpPlatform({
        requestBody,
    }: {
        requestBody: PlatformSetupRequest,
    }): CancelablePromise<PlatformLoginResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/platform/setup',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
