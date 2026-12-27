/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintTypeDefinitionRequest } from '../models/ComplaintTypeDefinitionRequest';
import type { ComplaintTypeResponse } from '../models/ComplaintTypeResponse';
import type { ComplaintTypeRevisionRequest } from '../models/ComplaintTypeRevisionRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintTypesService {
    /**
     * List Complaint Types
     * Without `include_inactive`: the types a customer may choose (active, in an active department).
     * @returns ComplaintTypeResponse Successful Response
     * @throws ApiError
     */
    public static listComplaintTypes({
        includeInactive = false,
    }: {
        includeInactive?: boolean,
    }): CancelablePromise<Array<ComplaintTypeResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaint-types',
            query: {
                'include_inactive': includeInactive,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Define Complaint Type
     * @returns ComplaintTypeResponse Successful Response
     * @throws ApiError
     */
    public static defineComplaintType({
        requestBody,
    }: {
        requestBody: ComplaintTypeDefinitionRequest,
    }): CancelablePromise<ComplaintTypeResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/complaint-types',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Revise Complaint Type
     * @returns ComplaintTypeResponse Successful Response
     * @throws ApiError
     */
    public static reviseComplaintType({
        complaintTypeId,
        requestBody,
    }: {
        complaintTypeId: string,
        requestBody: ComplaintTypeRevisionRequest,
    }): CancelablePromise<ComplaintTypeResponse> {
        return __request(OpenAPI, {
            method: 'PATCH',
            url: '/api/v1/complaint-types/{complaint_type_id}',
            path: {
                'complaint_type_id': complaintTypeId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
