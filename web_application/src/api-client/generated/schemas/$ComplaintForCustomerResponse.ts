/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintForCustomerResponse = {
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
        complaint_description: {
            type: 'string',
            isRequired: true,
        },
        status: {
            type: 'ComplaintStatus',
            isRequired: true,
        },
        resolution_summary: {
            type: 'any-of',
            contains: [{
                type: 'string',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        submitted_at: {
            type: 'string',
            isRequired: true,
            format: 'date-time',
        },
    },
} as const;
