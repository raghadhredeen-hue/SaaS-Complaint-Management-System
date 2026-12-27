/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $TenantAccountRevisionRequest = {
    description: `Only the fields sent are changed; a field sent as null is ignored. The address never changes.`,
    properties: {
        display_name: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 120,
                minLength: 1,
            }, {
                type: 'null',
            }],
        },
        access_status: {
            type: 'any-of',
            contains: [{
                type: 'TenantAccessStatus',
            }, {
                type: 'null',
            }],
        },
        subscription_plan_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
        },
    },
} as const;
