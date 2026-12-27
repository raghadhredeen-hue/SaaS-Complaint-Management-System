/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PlatformSetupRequest = {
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
        password: {
            type: 'string',
            isRequired: true,
            maxLength: 200,
            minLength: 8,
        },
    },
} as const;
