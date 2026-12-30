/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PermissionDelegationResponse = {
    properties: {
        permission_delegation_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        delegate_account_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        permission_code: {
            type: 'PermissionCode',
            isRequired: true,
        },
        granted_by_account_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        granted_at: {
            type: 'string',
            isRequired: true,
            format: 'date-time',
        },
    },
} as const;
