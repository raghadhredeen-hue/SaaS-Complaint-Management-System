/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintFormAnswerResponse = {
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
        answer: {
            type: 'any-of',
            contains: [{
                type: 'string',
            }, {
                type: 'number',
            }, {
                type: 'number',
            }],
            isRequired: true,
        },
    },
} as const;
