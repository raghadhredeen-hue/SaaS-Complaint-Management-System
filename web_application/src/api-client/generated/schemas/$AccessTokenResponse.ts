/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $AccessTokenResponse = {
    description: `The new access token of this device after a password change: the tokens of other devices stop working.`,
    properties: {
        access_token: {
            type: 'string',
            isRequired: true,
        },
    },
} as const;
