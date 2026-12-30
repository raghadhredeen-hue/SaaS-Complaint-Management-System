/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintResolutionRequest } from '../models/ComplaintResolutionRequest';
import type { ComplaintStatusTransitionForStaffResponse } from '../models/ComplaintStatusTransitionForStaffResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintResolutionService {
    /**
     * Resolve Complaint
     * @returns ComplaintStatusTransitionForStaffResponse Successful Response
     * @throws ApiError
     */
    public static resolveComplaint({
        complaintId,
        requestBody,
    }: {
        complaintId: string,
        requestBody: ComplaintResolutionRequest,
    }): CancelablePromise<ComplaintStatusTransitionForStaffResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/complaints/{complaint_id}/resolution',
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
