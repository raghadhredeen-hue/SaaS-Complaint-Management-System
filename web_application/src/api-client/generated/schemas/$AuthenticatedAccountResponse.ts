/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $AuthenticatedAccountResponse = {
    description: `The permission codes let the frontend show only what the account may use; the server still checks each call.`,
    properties: {
        account_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        account_type: {
            type: 'AccountType',
            isRequired: true,
        },
        display_name: {
            type: 'string',
            isRequired: true,
        },
        email: {
            type: 'string',
            isRequired: true,
        },
        phone_number: {
            type: 'any-of',
            contains: [{
                type: 'string',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        preferred_language: {
            type: 'InterfaceLanguage',
            isRequired: true,
        },
        department_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        permission_codes: {
            type: 'array',
            contains: {
                type: 'PermissionCode',
            },
            isRequired: true,
        },
    },
} as const;
