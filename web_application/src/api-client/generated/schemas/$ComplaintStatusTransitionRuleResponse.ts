/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintStatusTransitionRuleResponse = {
    properties: {
        previous_status: {
            type: 'ComplaintStatus',
            isRequired: true,
        },
        new_status: {
            type: 'ComplaintStatus',
            isRequired: true,
        },
        required_inputs: {
            type: 'array',
            contains: {
                type: 'string',
            },
            isRequired: true,
        },
    },
} as const;
