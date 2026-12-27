/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ComplaintAttachmentFileType } from './ComplaintAttachmentFileType';
export type ComplaintAttachmentResponse = {
    complaint_attachment_id: string;
    file_name: string;
    file_type: ComplaintAttachmentFileType;
    size_in_bytes: number;
    uploaded_at: string;
    uploaded_by_customer: boolean;
    uploaded_by_this_account: boolean;
    uploaded_by_display_name: (string | null);
};

