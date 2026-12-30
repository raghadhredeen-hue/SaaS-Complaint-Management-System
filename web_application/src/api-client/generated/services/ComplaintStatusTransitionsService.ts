/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintStatusTransitionForCustomerResponse } from '../models/ComplaintStatusTransitionForCustomerResponse';
import type { ComplaintStatusTransitionForStaffResponse } from '../models/ComplaintStatusTransitionForStaffResponse';
import type { ComplaintStatusTransitionRequest } from '../models/ComplaintStatusTransitionRequest';
import type { ComplaintStatusTransitionRuleResponse } from '../models/ComplaintStatusTransitionRuleResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintStatusTransitionsService {
    /**
     * List Complaint Status Transition Rules
     * @returns ComplaintStatusTransitionRuleResponse Successful Response
     * @throws ApiError
     */
    public static listComplaintStatusTransitionRules(): CancelablePromise<Array<ComplaintStatusTransitionRuleResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaint-status-transition-rules',
        });
    }
    /**
     * List Complaint Status Transitions
     * @returns any Successful Response
     * @throws ApiError
     */
    public static listComplaintStatusTransitions({
        complaintId,
    }: {
        complaintId: string,
    }): CancelablePromise<(Array<ComplaintStatusTransitionForStaffResponse> | Array<ComplaintStatusTransitionForCustomerResponse>)> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaints/{complaint_id}/status-transitions',
            path: {
                'complaint_id': complaintId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Record Complaint Status Transition
     * @returns ComplaintStatusTransitionForStaffResponse Successful Response
     * @throws ApiError
     */
    public static recordComplaintStatusTransition({
        complaintId,
        requestBody,
    }: {
        complaintId: string,
        requestBody: ComplaintStatusTransitionRequest,
    }): CancelablePromise<ComplaintStatusTransitionForStaffResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/complaints/{complaint_id}/status-transitions',
            path: {
                'complaint_id': complaintId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
