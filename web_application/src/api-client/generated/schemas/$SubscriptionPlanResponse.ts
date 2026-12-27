/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $SubscriptionPlanResponse = {
    properties: {
        subscription_plan_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        name_ar: {
            type: 'string',
            isRequired: true,
        },
        name_en: {
            type: 'string',
            isRequired: true,
        },
        max_active_employee_accounts: {
            type: 'any-of',
            contains: [{
                type: 'number',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        max_complaints_per_month: {
            type: 'any-of',
            contains: [{
                type: 'number',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        is_default: {
            type: 'boolean',
            isRequired: true,
        },
        tenant_count: {
            type: 'number',
            isRequired: true,
        },
    },
} as const;
