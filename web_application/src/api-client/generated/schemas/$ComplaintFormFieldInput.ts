/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintFormFieldInput = {
    properties: {
        key: {
            type: 'any-of',
            contains: [{
                type: 'string',
            }, {
                type: 'null',
            }],
        },
        field_type: {
            type: 'ComplaintFormFieldType',
            isRequired: true,
        },
        label_ar: {
            type: 'string',
            isRequired: true,
            maxLength: 100,
            minLength: 1,
        },
        label_en: {
            type: 'string',
            isRequired: true,
            maxLength: 100,
            minLength: 1,
        },
        is_required: {
            type: 'boolean',
        },
    },
} as const;
