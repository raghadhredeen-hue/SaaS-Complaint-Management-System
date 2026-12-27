/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $LoginResponse = {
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
        access_token: {
            type: 'string',
            isRequired: true,
        },
    },
} as const;
