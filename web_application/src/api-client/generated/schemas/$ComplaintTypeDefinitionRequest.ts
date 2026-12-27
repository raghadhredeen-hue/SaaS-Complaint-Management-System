/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintTypeDefinitionRequest = {
    properties: {
        department_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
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
        priority_level_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
    },
} as const;
