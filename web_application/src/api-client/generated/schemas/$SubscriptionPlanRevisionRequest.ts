/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $SubscriptionPlanRevisionRequest = {
    description: `Only the fields sent are changed. A limit sent as null becomes "no limit"; \`is_default\` accepts true only.`,
    properties: {
        name_ar: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 80,
                minLength: 1,
            }, {
                type: 'null',
            }],
        },
        name_en: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 80,
                minLength: 1,
            }, {
                type: 'null',
            }],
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
        },
        is_default: {
            type: 'any-of',
            contains: [{
                type: 'boolean',
            }, {
                type: 'null',
            }],
        },
    },
} as const;
