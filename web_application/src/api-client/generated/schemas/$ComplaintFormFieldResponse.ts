/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintFormFieldResponse = {
    properties: {
        key: {
            type: 'string',
            isRequired: true,
        },
        field_type: {
            type: 'ComplaintFormFieldType',
            isRequired: true,
        },
        label_ar: {
            type: 'string',
            isRequired: true,
        },
        label_en: {
            type: 'string',
            isRequired: true,
        },
        is_required: {
            type: 'boolean',
            isRequired: true,
        },
    },
} as const;
