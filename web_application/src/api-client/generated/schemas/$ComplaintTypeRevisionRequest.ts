/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintTypeRevisionRequest = {
    properties: {
        department_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
        },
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
        priority_level_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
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
