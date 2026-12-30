/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { Body_add_complaint_attachment } from '../models/Body_add_complaint_attachment';
import type { ComplaintAttachmentResponse } from '../models/ComplaintAttachmentResponse';
import type { ComplaintAttachmentRulesResponse } from '../models/ComplaintAttachmentRulesResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ComplaintAttachmentsService {
    /**
     * Get Complaint Attachment Rules
     * @returns ComplaintAttachmentRulesResponse Successful Response
     * @throws ApiError
     */
    public static getComplaintAttachmentRules(): CancelablePromise<ComplaintAttachmentRulesResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaint-attachment-rules',
        });
    }
    /**
     * Add Complaint Attachment
     * @returns ComplaintAttachmentResponse Successful Response
     * @throws ApiError
     */
    public static addComplaintAttachment({
        complaintId,
        formData,
    }: {
        complaintId: string,
        formData: Body_add_complaint_attachment,
    }): CancelablePromise<ComplaintAttachmentResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/v1/complaints/{complaint_id}/attachments',
            path: {
                'complaint_id': complaintId,
            },
            formData: formData,
            mediaType: 'multipart/form-data',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * List Complaint Attachments
     * @returns ComplaintAttachmentResponse Successful Response
     * @throws ApiError
     */
    public static listComplaintAttachments({
        complaintId,
    }: {
        complaintId: string,
    }): CancelablePromise<Array<ComplaintAttachmentResponse>> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaints/{complaint_id}/attachments',
            path: {
                'complaint_id': complaintId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Download Complaint Attachment
     * @returns binary Successful Response
     * @throws ApiError
     */
    public static downloadComplaintAttachment({
        complaintId,
        complaintAttachmentId,
    }: {
        complaintId: string,
        complaintAttachmentId: string,
    }): CancelablePromise<Blob> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/v1/complaints/{complaint_id}/attachments/{complaint_attachment_id}',
            path: {
                'complaint_id': complaintId,
                'complaint_attachment_id': complaintAttachmentId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Remove Complaint Attachment
     * @returns void
     * @throws ApiError
     */
    public static removeComplaintAttachment({
        complaintId,
        complaintAttachmentId,
    }: {
        complaintId: string,
        complaintAttachmentId: string,
    }): CancelablePromise<void> {
        return __request(OpenAPI, {
            method: 'DELETE',
            url: '/api/v1/complaints/{complaint_id}/attachments/{complaint_attachment_id}',
            path: {
                'complaint_id': complaintId,
                'complaint_attachment_id': complaintAttachmentId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
