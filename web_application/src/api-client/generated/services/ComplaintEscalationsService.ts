/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintEscalationRequest } from '../models/ComplaintEscalationRequest';
import type { ComplaintEscalationResponse } from '../models/ComplaintEscalationResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintEscalationsService {
    /**
     * List Complaint Escalations
     * @returns ComplaintEscalationResponse Successful Response
     * @throws ApiError
     */
    public static listComplaintEscalations({
        complaintId,
    }: {
        complaintId: string,
    }): CancelablePromise<Array<ComplaintEscalationResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaints/{complaint_id}/escalations',
            path: {
                'complaint_id': complaintId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Escalate Complaint
     * @returns ComplaintEscalationResponse Successful Response
     * @throws ApiError
     */
    public static escalateComplaint({
        complaintId,
        requestBody,
    }: {
        complaintId: string,
        requestBody: ComplaintEscalationRequest,
    }): CancelablePromise<ComplaintEscalationResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/complaints/{complaint_id}/escalations',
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
