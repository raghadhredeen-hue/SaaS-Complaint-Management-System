/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PasswordChangeRequest = {
    description: `Changes a known password from the profile (FR-27).`,
    properties: {
        current_password: {
            type: 'string',
            isRequired: true,
            maxLength: 200,
            minLength: 1,
        },
        new_password: {
            type: 'string',
            isRequired: true,
            maxLength: 200,
            minLength: 8,
        },
    },
} as const;
