/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PlatformDashboardResponse } from '../models/PlatformDashboardResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class PlatformDashboardService {
    /**
     * Get Platform Dashboard
     * @returns PlatformDashboardResponse Successful Response
     * @throws ApiError
     */
    public static getPlatformDashboard(): CancelablePromise<PlatformDashboardResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/platform/dashboard',
        });
    }
}
