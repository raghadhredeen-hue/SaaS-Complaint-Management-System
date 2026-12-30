/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintAssignmentRequest } from '../models/ComplaintAssignmentRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintAssignmentService {
    /**
     * Assign Complaint
     * @returns void
     * @throws ApiError
     */
    public static assignComplaint({
        complaintId,
        requestBody,
    }: {
        complaintId: string,
        requestBody: ComplaintAssignmentRequest,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/v1/complaints/{complaint_id}/assignment',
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
