/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintDueDateRequest } from '../models/ComplaintDueDateRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintDueDateService {
    /**
     * Set Complaint Due Date
     * @returns void
     * @throws ApiError
     */
    public static setComplaintDueDate({
        complaintId,
        requestBody,
    }: {
        complaintId: string,
        requestBody: ComplaintDueDateRequest,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/v1/complaints/{complaint_id}/due-date',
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
