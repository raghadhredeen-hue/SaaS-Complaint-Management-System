/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $EmployeeAccountResponse = {
    properties: {
        account_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        display_name: {
            type: 'string',
            isRequired: true,
        },
        email: {
            type: 'string',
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
        role_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        preferred_language: {
            type: 'InterfaceLanguage',
            isRequired: true,
        },
        is_active: {
            type: 'boolean',
            isRequired: true,
        },
    },
} as const;
