/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PriorityLevelResponse } from '../models/PriorityLevelResponse';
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
}
