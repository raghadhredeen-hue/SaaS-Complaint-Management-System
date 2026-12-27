/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $EmployeeAccountCreationRequest = {
    properties: {
        display_name: {
            type: 'string',
            isRequired: true,
            maxLength: 120,
            minLength: 1,
        },
        email: {
            type: 'string',
            isRequired: true,
            maxLength: 254,
            minLength: 3,
        },
        department_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        role_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        preferred_language: {
            type: 'InterfaceLanguage',
            isRequired: true,
        },
    },
} as const;
