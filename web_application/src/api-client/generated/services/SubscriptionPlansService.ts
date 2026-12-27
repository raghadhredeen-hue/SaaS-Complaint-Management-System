/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SubscriptionPlanResponse } from '../models/SubscriptionPlanResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class SubscriptionPlansService {
    /**
     * List Subscription Plans
     * @returns SubscriptionPlanResponse Successful Response
     * @throws ApiError
     */
    public static listSubscriptionPlans(): CancelablePromise<Array<SubscriptionPlanResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/platform/subscription-plans',
        });
    }
}
