/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $DepartmentDefinitionRequest = {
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
        description: {
            type: 'string',
            maxLength: 1000,
        },
    },
} as const;
