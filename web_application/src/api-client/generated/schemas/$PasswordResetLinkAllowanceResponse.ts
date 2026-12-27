/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PasswordResetLinkAllowanceResponse = {
    description: `The same for any address: when the next link may be asked for, and how many are left before the 24-hour wait.`,
    properties: {
        next_request_allowed_at: {
            type: 'string',
            isRequired: true,
            format: 'date-time',
        },
        links_left: {
            type: 'number',
            isRequired: true,
        },
    },
} as const;
