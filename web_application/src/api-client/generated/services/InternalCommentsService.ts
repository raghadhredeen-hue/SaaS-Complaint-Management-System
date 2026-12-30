/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InternalCommentRequest } from '../models/InternalCommentRequest';
import type { InternalCommentResponse } from '../models/InternalCommentResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class InternalCommentsService {
    /**
     * List Internal Comments
     * @returns InternalCommentResponse Successful Response
     * @throws ApiError
     */
    public static listInternalComments({
        complaintId,
    }: {
        complaintId: string,
    }): CancelablePromise<Array<InternalCommentResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaints/{complaint_id}/internal-comments',
            path: {
                'complaint_id': complaintId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Post Internal Comment
     * @returns InternalCommentResponse Successful Response
     * @throws ApiError
     */
    public static postInternalComment({
        complaintId,
        requestBody,
    }: {
        complaintId: string,
        requestBody: InternalCommentRequest,
    }): CancelablePromise<InternalCommentResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/complaints/{complaint_id}/internal-comments',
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
    /**
     * Revise Internal Comment
     * @returns InternalCommentResponse Successful Response
     * @throws ApiError
     */
    public static reviseInternalComment({
        complaintId,
        internalCommentId,
        requestBody,
    }: {
        complaintId: string,
        internalCommentId: string,
        requestBody: InternalCommentRequest,
    }): CancelablePromise<InternalCommentResponse> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/v1/complaints/{complaint_id}/internal-comments/{internal_comment_id}',
            path: {
                'complaint_id': complaintId,
                'internal_comment_id': internalCommentId,
            },
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Delete Internal Comment
     * @returns void
     * @throws ApiError
     */
    public static deleteInternalComment({
        complaintId,
        internalCommentId,
    }: {
        complaintId: string,
        internalCommentId: string,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'DELETE',
            url: '/api/v1/complaints/{complaint_id}/internal-comments/{internal_comment_id}',
            path: {
                'complaint_id': complaintId,
                'internal_comment_id': internalCommentId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
