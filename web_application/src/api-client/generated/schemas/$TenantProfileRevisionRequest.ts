/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $TenantProfileRevisionRequest = {
    description: `The whole form: the tenant admin sends every field, and an empty optional field clears it.`,
    properties: {
        organization_name_ar: {
            type: 'string',
            isRequired: true,
            maxLength: 120,
            minLength: 1,
        },
        organization_name_en: {
            type: 'string',
            isRequired: true,
            maxLength: 120,
            minLength: 1,
        },
        contact_email: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 320,
                minLength: 1,
                pattern: '^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$',
            }, {
                type: 'null',
            }],
        },
        contact_phone_number: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 30,
                minLength: 1,
                pattern: '^\\+?[0-9][0-9 ()\\-]{3,29}$',
            }, {
                type: 'null',
            }],
        },
        postal_address: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 300,
                minLength: 1,
            }, {
                type: 'null',
            }],
        },
        working_hours: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 200,
                minLength: 1,
            }, {
                type: 'null',
            }],
        },
        time_zone: {
            type: 'any-of',
            contains: [{
                type: 'string',
            }, {
                type: 'null',
            }],
        },
    },
} as const;
