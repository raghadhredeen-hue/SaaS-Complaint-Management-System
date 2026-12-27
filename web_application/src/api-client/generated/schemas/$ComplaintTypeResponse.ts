/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintTypeResponse = {
    properties: {
        complaint_type_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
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
        priority_level_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        is_active: {
            type: 'boolean',
            isRequired: true,
        },
        department_name_ar: {
            type: 'string',
            isRequired: true,
        },
        department_name_en: {
            type: 'string',
            isRequired: true,
        },
    },
} as const;
