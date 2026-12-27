/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintFormAnswerResponse } from '../models/ComplaintFormAnswerResponse';
import type { ComplaintFormPublicationRequest } from '../models/ComplaintFormPublicationRequest';
import type { ComplaintFormResponse } from '../models/ComplaintFormResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintFormService {
    /**
     * Get Complaint Form
     * The published form: the customer fills it, the staff and the tenant admin read it.
     * @returns ComplaintFormResponse Successful Response
     * @throws ApiError
     */
    public static getComplaintForm(): CancelablePromise<ComplaintFormResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaint-form',
        });
    }
    /**
     * Publish Complaint Form
     * @returns ComplaintFormResponse Successful Response
     * @throws ApiError
     */
    public static publishComplaintForm({
        requestBody,
    }: {
        requestBody: ComplaintFormPublicationRequest,
    }): CancelablePromise<ComplaintFormResponse> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/v1/complaint-form',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * List Complaint Form Answers
     * @returns ComplaintFormAnswerResponse Successful Response
     * @throws ApiError
     */
    public static listComplaintFormAnswers({
        complaintId,
    }: {
        complaintId: string,
    }): CancelablePromise<Array<ComplaintFormAnswerResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaints/{complaint_id}/form-answers',
            path: {
                'complaint_id': complaintId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
