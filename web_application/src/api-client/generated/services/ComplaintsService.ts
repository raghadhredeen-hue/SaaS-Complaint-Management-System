/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintForCustomerResponse } from '../models/ComplaintForCustomerResponse';
import type { ComplaintForStaffResponse } from '../models/ComplaintForStaffResponse';
import type { ComplaintListingOrder } from '../models/ComplaintListingOrder';
import type { ComplaintListingPageResponse } from '../models/ComplaintListingPageResponse';
import type { ComplaintSubmissionRequest } from '../models/ComplaintSubmissionRequest';
import type { SubmittedComplaintResponse } from '../models/SubmittedComplaintResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintsService {
    /**
     * Submit Complaint
     * @returns SubmittedComplaintResponse Successful Response
     * @throws ApiError
     */
    public static submitComplaint({
        requestBody,
    }: {
        requestBody: ComplaintSubmissionRequest,
    }): CancelablePromise<SubmittedComplaintResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/complaints',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * List Complaints
     * @returns ComplaintListingPageResponse Successful Response
     * @throws ApiError
     */
    public static listComplaints({
        order,
        pageNumber = 1,
    }: {
        /**
         * newest_first when not given.
         */
        order?: (ComplaintListingOrder | null),
        pageNumber?: number,
    }): CancelablePromise<ComplaintListingPageResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaints',
            query: {
                'order': order,
                'page_number': pageNumber,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Get Complaint
     * @returns any Successful Response
     * @throws ApiError
     */
    public static getComplaint({
        complaintId,
    }: {
        complaintId: string,
    }): CancelablePromise<(ComplaintForStaffResponse | ComplaintForCustomerResponse)> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaints/{complaint_id}',
            path: {
                'complaint_id': complaintId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
