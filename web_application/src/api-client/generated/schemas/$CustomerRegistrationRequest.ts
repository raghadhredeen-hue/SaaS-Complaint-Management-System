/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $CustomerRegistrationRequest = {
    description: `A customer creates their own account (FR-38). The language is the one the page is shown in.`,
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
        phone_number: {
            type: 'string',
            maxLength: 60,
        },
        password: {
            type: 'string',
            isRequired: true,
            maxLength: 200,
            minLength: 8,
        },
        preferred_language: {
            type: 'InterfaceLanguage',
            isRequired: true,
        },
    },
} as const;
