/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PriorityLevelDefinitionRequest } from '../models/PriorityLevelDefinitionRequest';
import type { PriorityLevelResponse } from '../models/PriorityLevelResponse';
import type { PriorityLevelRevisionRequest } from '../models/PriorityLevelRevisionRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class PriorityLevelsService {
    /**
     * List Priority Levels
     * @returns PriorityLevelResponse Successful Response
     * @throws ApiError
     */
    public static listPriorityLevels({
        includeInactive = false,
    }: {
        includeInactive?: boolean,
    }): CancelablePromise<Array<PriorityLevelResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/priority-levels',
            query: {
                'include_inactive': includeInactive,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Define Priority Level
     * @returns PriorityLevelResponse Successful Response
     * @throws ApiError
     */
    public static definePriorityLevel({
        requestBody,
    }: {
        requestBody: PriorityLevelDefinitionRequest,
    }): CancelablePromise<Array<PriorityLevelResponse>> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/priority-levels',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Revise Priority Level
     * @returns PriorityLevelResponse Successful Response
     * @throws ApiError
     */
    public static revisePriorityLevel({
        priorityLevelId,
        requestBody,
    }: {
        priorityLevelId: string,
        requestBody: PriorityLevelRevisionRequest,
    }): CancelablePromise<Array<PriorityLevelResponse>> {
        return __request(OpenAPI, {
            method: 'PATCH',
            url: '/api/v1/priority-levels/{priority_level_id}',
            path: {
                'priority_level_id': priorityLevelId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
