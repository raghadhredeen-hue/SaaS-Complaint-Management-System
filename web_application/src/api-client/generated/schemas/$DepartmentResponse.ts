/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $DepartmentResponse = {
    properties: {
        department_id: {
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
        description: {
            type: 'string',
            isRequired: true,
        },
        is_active: {
            type: 'boolean',
            isRequired: true,
        },
    },
} as const;
