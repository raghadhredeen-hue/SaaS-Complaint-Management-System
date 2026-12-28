/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintDepartmentRoutingRequest } from '../models/ComplaintDepartmentRoutingRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintDepartmentRoutingService {
    /**
     * Route Complaint To Department
     * @returns void
     * @throws ApiError
     */
    public static routeComplaintToDepartment({
        complaintId,
        requestBody,
    }: {
        complaintId: string,
        requestBody: ComplaintDepartmentRoutingRequest,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/v1/complaints/{complaint_id}/department',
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
