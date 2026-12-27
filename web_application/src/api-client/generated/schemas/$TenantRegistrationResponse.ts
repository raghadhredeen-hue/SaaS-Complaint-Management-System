/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $TenantRegistrationResponse = {
    properties: {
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
    },
} as const;
