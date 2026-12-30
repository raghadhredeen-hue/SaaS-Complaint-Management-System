/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintStatusTransitionForCustomerResponse } from '../models/ComplaintStatusTransitionForCustomerResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintStatusTransitionsService {
    /**
     * List Complaint Status Transitions
     * @returns ComplaintStatusTransitionForCustomerResponse Successful Response
     * @throws ApiError
     */
    public static listComplaintStatusTransitions({
        complaintId,
    }: {
        complaintId: string,
    }): CancelablePromise<Array<ComplaintStatusTransitionForCustomerResponse>> {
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
}
