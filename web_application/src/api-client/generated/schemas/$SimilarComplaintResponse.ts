/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $SimilarComplaintResponse = {
    properties: {
        complaint_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        reference_number: {
            type: 'string',
            isRequired: true,
        },
        complaint_title: {
            type: 'string',
            isRequired: true,
        },
        status: {
            type: 'ComplaintStatus',
            isRequired: true,
        },
        similarity: {
            type: 'number',
            isRequired: true,
        },
    },
} as const;
