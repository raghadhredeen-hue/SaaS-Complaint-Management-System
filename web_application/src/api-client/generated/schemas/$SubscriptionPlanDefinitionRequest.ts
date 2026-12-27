/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $SubscriptionPlanDefinitionRequest = {
    properties: {
        name_ar: {
            type: 'string',
            isRequired: true,
            maxLength: 80,
            minLength: 1,
        },
        name_en: {
            type: 'string',
            isRequired: true,
            maxLength: 80,
            minLength: 1,
        },
        max_active_employee_accounts: {
            type: 'any-of',
            contains: [{
                type: 'number',
                maximum: 1000000,
                minimum: 1,
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        max_complaints_per_month: {
            type: 'any-of',
            contains: [{
                type: 'number',
                maximum: 1000000,
                minimum: 1,
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
    },
} as const;
