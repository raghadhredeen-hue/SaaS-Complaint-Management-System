/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $RoleRevisionRequest = {
    description: `Only the fields sent are changed; a field sent as null is ignored.`,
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
        permission_codes: {
            type: 'any-of',
            contains: [{
                type: 'array',
                contains: {
                    type: 'PermissionCode',
                },
            }, {
                type: 'null',
            }],
        },
    },
} as const;
