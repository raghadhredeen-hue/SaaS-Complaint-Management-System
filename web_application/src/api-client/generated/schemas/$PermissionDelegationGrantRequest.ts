/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PermissionDelegationGrantRequest = {
    properties: {
        delegate_account_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        permission_code: {
            type: 'PermissionCode',
            isRequired: true,
        },
    },
} as const;
