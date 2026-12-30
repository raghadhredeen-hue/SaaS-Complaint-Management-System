/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintPriorityLevelAssignmentRequest } from '../models/ComplaintPriorityLevelAssignmentRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintPriorityAssignmentService {
    /**
     * Assign Complaint Priority Level
     * @returns void
     * @throws ApiError
     */
    public static assignComplaintPriorityLevel({
        complaintId,
        requestBody,
    }: {
        complaintId: string,
        requestBody: ComplaintPriorityLevelAssignmentRequest,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/v1/complaints/{complaint_id}/priority-level',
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
