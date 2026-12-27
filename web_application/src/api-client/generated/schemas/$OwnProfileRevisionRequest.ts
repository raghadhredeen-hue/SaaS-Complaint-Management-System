/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $OwnProfileRevisionRequest = {
    description: `Only the fields sent change (FR-26). An empty \`phone_number\` clears it.`,
    properties: {
        display_name: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 120,
                minLength: 1,
            }, {
                type: 'null',
            }],
        },
        phone_number: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 60,
            }, {
                type: 'null',
            }],
        },
        preferred_language: {
            type: 'any-of',
            contains: [{
                type: 'InterfaceLanguage',
            }, {
                type: 'null',
            }],
        },
    },
} as const;
