/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AiAnalysisSettingsResponse } from '../models/AiAnalysisSettingsResponse';
import type { AiAnalysisSettingsRevisionRequest } from '../models/AiAnalysisSettingsRevisionRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class AiAnalysisSettingsService {
    /**
     * Get Ai Analysis Settings
     * @returns AiAnalysisSettingsResponse Successful Response
     * @throws ApiError
     */
    public static getAiAnalysisSettings(): CancelablePromise<AiAnalysisSettingsResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/ai-analysis-settings',
        });
    }
    /**
     * Revise Ai Analysis Settings
     * @returns AiAnalysisSettingsResponse Successful Response
     * @throws ApiError
     */
    public static reviseAiAnalysisSettings({
        requestBody,
    }: {
        requestBody: AiAnalysisSettingsRevisionRequest,
    }): CancelablePromise<AiAnalysisSettingsResponse> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/v1/ai-analysis-settings',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
