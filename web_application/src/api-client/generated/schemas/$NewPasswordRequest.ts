/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $NewPasswordRequest = {
    description: `Sets a new password with the token of a password reset link (FR-27).`,
    properties: {
        password_reset_token: {
            type: 'string',
            isRequired: true,
            maxLength: 2000,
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
