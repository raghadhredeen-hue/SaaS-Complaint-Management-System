/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ActiveTenantComplaintCountResponse = {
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
        complaint_count: {
            type: 'number',
            isRequired: true,
        },
    },
} as const;
