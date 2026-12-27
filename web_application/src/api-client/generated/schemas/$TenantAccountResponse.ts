/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $TenantAccountResponse = {
    properties: {
        tenant_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        tenant_slug: {
            type: 'string',
            isRequired: true,
        },
        display_name: {
            type: 'string',
            isRequired: true,
        },
        access_status: {
            type: 'TenantAccessStatus',
            isRequired: true,
        },
        registration_source: {
            type: 'TenantRegistrationSource',
            isRequired: true,
        },
        registered_at: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'date-time',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        subscription_plan_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
    },
} as const;
