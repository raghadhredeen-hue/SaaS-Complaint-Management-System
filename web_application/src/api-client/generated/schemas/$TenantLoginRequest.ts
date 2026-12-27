/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $TenantLoginRequest = {
    description: `The organization's login (\`POST /auth/login\`): the page may name itself (\`login_portal.py\`). The platform login does not.`,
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
        login_portal: {
            type: 'any-of',
            contains: [{
                type: 'LoginPortal',
            }, {
                type: 'null',
            }],
        },
    },
} as const;
