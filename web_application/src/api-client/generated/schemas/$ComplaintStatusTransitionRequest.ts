/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintStatusTransitionRequest = {
    properties: {
        new_status: {
            type: 'ComplaintStatus',
            isRequired: true,
        },
        transition_reason: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 1000,
            }, {
                type: 'null',
            }],
        },
    },
} as const;
