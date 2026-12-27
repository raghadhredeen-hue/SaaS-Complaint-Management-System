/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $DepartmentRevisionRequest = {
    properties: {
        name_ar: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 80,
                minLength: 1,
            }, {
                type: 'null',
            }],
        },
        name_en: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 80,
                minLength: 1,
            }, {
                type: 'null',
            }],
        },
        description: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 1000,
            }, {
                type: 'null',
            }],
        },
        is_active: {
            type: 'any-of',
            contains: [{
                type: 'boolean',
            }, {
                type: 'null',
            }],
        },
    },
} as const;
