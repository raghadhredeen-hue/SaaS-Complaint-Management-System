/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintStatusTransitionForCustomerResponse = {
    properties: {
        complaint_status_transition_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        previous_status: {
            type: 'any-of',
            contains: [{
                type: 'ComplaintStatus',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        new_status: {
            type: 'ComplaintStatus',
            isRequired: true,
        },
        changed_at: {
            type: 'string',
            isRequired: true,
            format: 'date-time',
        },
    },
} as const;
