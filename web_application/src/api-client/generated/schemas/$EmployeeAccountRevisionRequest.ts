/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $EmployeeAccountRevisionRequest = {
    description: `Only the fields sent are changed; a field sent as null is ignored. The email cannot be sent: it never changes.`,
    properties: {
        display_name: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 120,
                minLength: 1,
            }, {
                type: 'null',
            }],
        },
        department_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
        },
        role_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
        },
        preferred_language: {
            type: 'any-of',
            contains: [{
                type: 'InterfaceLanguage',
            }, {
                type: 'null',
            }],
        },
    },
} as const;
