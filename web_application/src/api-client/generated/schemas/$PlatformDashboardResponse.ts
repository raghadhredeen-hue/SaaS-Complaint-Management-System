/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PlatformDashboardResponse = {
    description: `FR-03. \`complaint_count\` is the active tenants' complaints since they began: the sum of \`active_tenants\`.`,
    properties: {
        registered_tenant_count: {
            type: 'number',
            isRequired: true,
        },
        active_tenant_count: {
            type: 'number',
            isRequired: true,
        },
        complaint_count: {
            type: 'number',
            isRequired: true,
        },
        active_tenants: {
            type: 'array',
            contains: {
                type: 'ActiveTenantComplaintCountResponse',
            },
            isRequired: true,
        },
    },
} as const;
