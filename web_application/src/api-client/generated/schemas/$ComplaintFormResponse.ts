/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $ComplaintFormResponse = {
    description: `The published form; without one, no version and no fields (a complaint is its title and description).`,
    properties: {
        complaint_form_version_id: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'uuid',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        version_number: {
            type: 'any-of',
            contains: [{
                type: 'number',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        published_at: {
            type: 'any-of',
            contains: [{
                type: 'string',
                format: 'date-time',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        fields: {
            type: 'array',
            contains: {
                type: 'ComplaintFormFieldResponse',
            },
            isRequired: true,
        },
        maximum_fields: {
            type: 'number',
            isRequired: true,
        },
    },
} as const;
