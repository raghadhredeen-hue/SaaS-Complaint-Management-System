/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PasswordResetLinkRequest = {
    description: `Asks for a password reset link (FR-27). The answer never says whether the email exists.`,
    properties: {
        email: {
            type: 'string',
            isRequired: true,
            maxLength: 254,
            minLength: 3,
        },
    },
} as const;
