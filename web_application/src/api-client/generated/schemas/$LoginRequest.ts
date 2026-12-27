/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $LoginRequest = {
    properties: {
        email: {
            type: 'string',
            isRequired: true,
            maxLength: 254,
            minLength: 3,
        },
        password: {
            type: 'string',
            isRequired: true,
            maxLength: 200,
            minLength: 1,
        },
    },
} as const;
