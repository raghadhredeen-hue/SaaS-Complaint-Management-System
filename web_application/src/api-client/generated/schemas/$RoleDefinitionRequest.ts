/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $RoleDefinitionRequest = {
    properties: {
        name_ar: {
            type: 'string',
            isRequired: true,
            maxLength: 80,
            minLength: 1,
        },
        name_en: {
            type: 'string',
            isRequired: true,
            maxLength: 80,
            minLength: 1,
        },
        permission_codes: {
            type: 'array',
            contains: {
                type: 'PermissionCode',
            },
            isRequired: true,
        },
    },
} as const;
