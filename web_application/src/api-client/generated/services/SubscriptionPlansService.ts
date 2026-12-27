/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SubscriptionPlanDefinitionRequest } from '../models/SubscriptionPlanDefinitionRequest';
import type { SubscriptionPlanResponse } from '../models/SubscriptionPlanResponse';
import type { SubscriptionPlanRevisionRequest } from '../models/SubscriptionPlanRevisionRequest';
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
    /**
     * Define Subscription Plan
     * @returns SubscriptionPlanResponse Successful Response
     * @throws ApiError
     */
    public static defineSubscriptionPlan({
        requestBody,
    }: {
        requestBody: SubscriptionPlanDefinitionRequest,
    }): CancelablePromise<SubscriptionPlanResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/platform/subscription-plans',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Revise Subscription Plan
     * @returns SubscriptionPlanResponse Successful Response
     * @throws ApiError
     */
    public static reviseSubscriptionPlan({
        subscriptionPlanId,
        requestBody,
    }: {
        subscriptionPlanId: string,
        requestBody: SubscriptionPlanRevisionRequest,
    }): CancelablePromise<SubscriptionPlanResponse> {
        return __request(OpenAPI, {
            method: 'PATCH',
            url: '/api/v1/platform/subscription-plans/{subscription_plan_id}',
            path: {
                'subscription_plan_id': subscriptionPlanId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Delete Subscription Plan
     * @returns void
     * @throws ApiError
     */
    public static deleteSubscriptionPlan({
        subscriptionPlanId,
    }: {
        subscriptionPlanId: string,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'DELETE',
            url: '/api/v1/platform/subscription-plans/{subscription_plan_id}',
            path: {
                'subscription_plan_id': subscriptionPlanId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
