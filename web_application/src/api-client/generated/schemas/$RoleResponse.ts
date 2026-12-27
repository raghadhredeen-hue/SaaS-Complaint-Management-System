/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $RoleResponse = {
    properties: {
        role_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        name_ar: {
            type: 'string',
            isRequired: true,
        },
        name_en: {
            type: 'string',
            isRequired: true,
        },
        permission_codes: {
            type: 'array',
            contains: {
                type: 'PermissionCode',
            },
            isRequired: true,
        },
        is_default: {
            type: 'boolean',
            isRequired: true,
        },
        employee_count: {
            type: 'number',
            isRequired: true,
        },
    },
} as const;
