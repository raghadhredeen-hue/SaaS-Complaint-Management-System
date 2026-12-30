/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SimilarComplaintsResponse } from '../models/SimilarComplaintsResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class SimilarComplaintsService {
    /**
     * List Similar Complaints
     * FR-35: the staff only; the list keeps the account's visibility (ADR-018).
     * @returns SimilarComplaintsResponse Successful Response
     * @throws ApiError
     */
    public static listSimilarComplaints({
        complaintId,
    }: {
        complaintId: string,
    }): CancelablePromise<SimilarComplaintsResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaints/{complaint_id}/similar-complaints',
            path: {
                'complaint_id': complaintId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
