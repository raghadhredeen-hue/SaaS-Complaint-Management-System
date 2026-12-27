/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintAttachmentResponse = {
    properties: {
        complaint_attachment_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        file_name: {
            type: 'string',
            isRequired: true,
        },
        file_type: {
            type: 'ComplaintAttachmentFileType',
            isRequired: true,
        },
        size_in_bytes: {
            type: 'number',
            isRequired: true,
        },
        uploaded_at: {
            type: 'string',
            isRequired: true,
            format: 'date-time',
        },
        uploaded_by_customer: {
            type: 'boolean',
            isRequired: true,
        },
        uploaded_by_this_account: {
            type: 'boolean',
            isRequired: true,
        },
        uploaded_by_display_name: {
            type: 'any-of',
            contains: [{
                type: 'string',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
    },
} as const;
