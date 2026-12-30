/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintStatusTransitionForStaffResponse = {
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
        changed_by_account_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        changed_by_display_name: {
            type: 'any-of',
            contains: [{
                type: 'string',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        changed_at: {
            type: 'string',
            isRequired: true,
            format: 'date-time',
        },
        transition_reason: {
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
